"""Phase 5: TAC Code Optimizer (Constant Folding, Propagation, Algebraic Simplification, DCE)."""

import ast
from typing import Any, Dict, List, Optional, Set, Tuple
from .ir_generator import TACInstruction


def _parse_literal(val: Any) -> Tuple[bool, Any]:
    if not isinstance(val, str):
        return False, None
    if val == "true":
        return True, True
    if val == "false":
        return True, False
    if (val.startswith("'") and val.endswith("'")) or (val.startswith('"') and val.endswith('"')):
        try:
            return True, ast.literal_eval(val)
        except Exception:
            return False, None
    try:
        if "." in val:
            return True, float(val)
        return True, int(val)
    except ValueError:
        return False, None


def _format_literal(val: Any) -> str:
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, str):
        return repr(val)
    return str(val)


def _eval_binop(op: str, a: Any, b: Any) -> Tuple[bool, Any]:
    try:
        if op == "+":
            return True, a + b
        if op == "-":
            return True, a - b
        if op == "*":
            return True, a * b
        if op == "/":
            if b == 0:
                return False, None
            if isinstance(a, int) and isinstance(b, int):
                quotient = abs(a) // abs(b)
                return True, -quotient if (a < 0) != (b < 0) else quotient
            return True, a / b
        if op == "%":
            if b == 0:
                return False, None
            if isinstance(a, int) and isinstance(b, int):
                quotient = abs(a) // abs(b)
                quotient = -quotient if (a < 0) != (b < 0) else quotient
                return True, a - quotient * b
            return True, a % b
        if op == "==":
            return True, a == b
        if op == "!=":
            return True, a != b
        if op == "<":
            return True, a < b
        if op == "<=":
            return True, a <= b
        if op == ">":
            return True, a > b
        if op == ">=":
            return True, a >= b
        if op == "&&":
            return True, bool(a) and bool(b)
        if op == "||":
            return True, bool(a) or bool(b)
    except Exception:
        return False, None
    return False, None


class TACOptimizer:
    """Applies classic local & peephole optimizations on Three-Address Code."""

    def optimize(self, instructions: List[TACInstruction]) -> Tuple[List[TACInstruction], Dict[str, int]]:
        stats = {
            "constants_folded": 0,
            "constants_propagated": 0,
            "algebraic_simplified": 0,
            "dead_code_removed": 0,
            "before_count": len(instructions),
            "after_count": len(instructions),
        }

        current = [
            TACInstruction(op=i.op, arg1=i.arg1, arg2=i.arg2, result=i.result)
            for i in instructions
        ]

        # Run 2 iterations to allow cascading folding -> propagation -> DCE
        for _ in range(2):
            current = self._fold_and_propagate(current, stats)
            current = self._dead_code_elimination(current, stats)

        stats["after_count"] = len(current)
        return current, stats

    def _fold_and_propagate(
        self, instructions: List[TACInstruction], stats: Dict[str, int]
    ) -> List[TACInstruction]:
        consts: Dict[str, str] = {}
        out: List[TACInstruction] = []

        def sub(val: Any) -> Any:
            if isinstance(val, str) and val in consts:
                stats["constants_propagated"] += 1
                return consts[val]
            return val

        for inst in instructions:
            # Basic block boundaries invalidate known constants
            if inst.op in ("FUNC_BEGIN", "FUNC_END", "LABEL", "GOTO", "IF_FALSE", "CALL", "INPUT"):
                if inst.op == "IF_FALSE":
                    inst.arg1 = sub(inst.arg1)
                consts.clear()
                out.append(inst)
                continue

            if inst.op == "ASSIGN":
                inst.arg1 = sub(inst.arg1)
                is_lit, _ = _parse_literal(inst.arg1)
                if is_lit and isinstance(inst.result, str):
                    consts[inst.result] = inst.arg1
                elif isinstance(inst.result, str):
                    consts.pop(inst.result, None)
                out.append(inst)
                continue

            if inst.op == "UNARY":
                op = inst.arg1
                operand = sub(inst.arg2)
                is_lit, val = _parse_literal(operand)
                if is_lit:
                    folded = (not bool(val)) if op == "!" else (-val if op == "-" else val)
                    lit_str = _format_literal(folded)
                    stats["constants_folded"] += 1
                    consts[inst.result] = lit_str
                    out.append(TACInstruction(op="ASSIGN", arg1=lit_str, result=inst.result))
                else:
                    inst.arg2 = operand
                    consts.pop(inst.result, None)
                    out.append(inst)
                continue

            if inst.op == "BINOP":
                op, right = inst.arg2
                left = sub(inst.arg1)
                right = sub(right)

                ok_l, val_l = _parse_literal(left)
                ok_r, val_r = _parse_literal(right)

                if ok_l and ok_r:
                    ok_f, folded = _eval_binop(op, val_l, val_r)
                    if ok_f:
                        lit_str = _format_literal(folded)
                        stats["constants_folded"] += 1
                        consts[inst.result] = lit_str
                        out.append(TACInstruction(op="ASSIGN", arg1=lit_str, result=inst.result))
                        continue

                # Algebraic simplifications
                simplified = self._algebraic_simplify(op, left, right)
                if simplified is not None:
                    stats["algebraic_simplified"] += 1
                    is_lit, _ = _parse_literal(simplified)
                    if is_lit:
                        consts[inst.result] = simplified
                    else:
                        consts.pop(inst.result, None)
                    out.append(TACInstruction(op="ASSIGN", arg1=simplified, result=inst.result))
                    continue

                inst.arg1 = left
                inst.arg2 = (op, right)
                consts.pop(inst.result, None)
                out.append(inst)
                continue

            if inst.op in ("ARG", "PRINT", "RETURN"):
                if inst.arg1 is not None:
                    inst.arg1 = sub(inst.arg1)
                out.append(inst)
                continue

            if inst.op == "PRINT_FMT":
                inst.arg2 = [sub(a) for a in inst.arg2]
                out.append(inst)
                continue

            if inst.op == "ARR_LOAD":
                inst.arg2 = sub(inst.arg2)
                consts.pop(inst.result, None)
                out.append(inst)
                continue

            if inst.op == "ARR_STORE":
                inst.arg1 = sub(inst.arg1)
                inst.arg2 = sub(inst.arg2)
                out.append(inst)
                continue

            out.append(inst)

        return out

    @staticmethod
    def _algebraic_simplify(op: str, left: str, right: str) -> Optional[str]:
        if op == "+":
            if right == "0":
                return left
            if left == "0":
                return right
        elif op == "-":
            if right == "0":
                return left
        elif op == "*":
            if right == "1":
                return left
            if left == "1":
                return right
            if right == "0" or left == "0":
                return "0"
        elif op == "/":
            if right == "1":
                return left
        return None

    def _dead_code_elimination(
        self, instructions: List[TACInstruction], stats: Dict[str, int]
    ) -> List[TACInstruction]:
        # 1. Remove unreachable code after unconditional GOTO or RETURN until LABEL/FUNC_END
        reachable: List[TACInstruction] = []
        dead = False
        for inst in instructions:
            if inst.op in ("LABEL", "FUNC_END", "FUNC_BEGIN"):
                dead = False
                reachable.append(inst)
                continue
            if dead:
                stats["dead_code_removed"] += 1
                continue
            reachable.append(inst)
            if inst.op in ("GOTO", "RETURN"):
                dead = True

        # 2. Collect all used temporaries (t0, t1, ...)
        used: Set[str] = set()
        for inst in reachable:
            if inst.op == "BINOP":
                used.add(str(inst.arg1))
                used.add(str(inst.arg2[1]))
            elif inst.op == "UNARY":
                used.add(str(inst.arg2))
            elif inst.op in ("ASSIGN", "ARG", "PRINT", "RETURN", "IF_FALSE"):
                if inst.arg1 is not None:
                    used.add(str(inst.arg1))
            elif inst.op == "PRINT_FMT":
                for a in inst.arg2:
                    used.add(str(a))
            elif inst.op == "ARR_LOAD":
                used.add(str(inst.arg2))
            elif inst.op == "ARR_STORE":
                used.add(str(inst.arg1))
                used.add(str(inst.arg2))
            elif inst.op == "ARR_ALLOC":
                used.add(str(inst.arg1))

        # 3. Drop pure assignments to unused temporaries (never drop CALLs!)
        final: List[TACInstruction] = []
        for inst in reachable:
            if (
                inst.op in ("ASSIGN", "BINOP", "UNARY")
                and isinstance(inst.result, str)
                and inst.result.startswith("t")
                and inst.result[1:].isdigit()
                and inst.result not in used
            ):
                stats["dead_code_removed"] += 1
                continue
            final.append(inst)

        return final
