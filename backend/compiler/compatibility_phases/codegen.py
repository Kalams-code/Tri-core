"""Phase 6: Target Code Generator (TAC -> Tri-Core Stack VM Assembly)."""

import ast
from typing import Any, List, Tuple
from ..ir_generator import TACInstruction

BINOP_TO_OPCODE = {
    "+": "ADD",
    "-": "SUB",
    "*": "MUL",
    "/": "DIV",
    "%": "MOD",
    "==": "EQ",
    "!=": "NE",
    "<": "LT",
    "<=": "LE",
    ">": "GT",
    ">=": "GE",
    "&&": "AND",
    "||": "OR",
}


def _is_literal(operand: Any) -> Tuple[bool, Any]:
    if not isinstance(operand, str):
        return False, None
    if operand == "true":
        return True, True
    if operand == "false":
        return True, False
    if (operand.startswith("'") and operand.endswith("'")) or (
        operand.startswith('"') and operand.endswith('"')
    ):
        try:
            return True, ast.literal_eval(operand)
        except Exception:
            return False, None
    try:
        if "." in operand:
            return True, float(operand)
        return True, int(operand)
    except ValueError:
        return False, None


class CodeGenerator:
    """Translates Three-Address Code (TAC) into Tri-Core Stack VM Assembly."""

    def __init__(self) -> None:
        self.assembly: List[Tuple[str, ...]] = []

    def _emit_push(self, operand: Any) -> None:
        is_lit, val = _is_literal(operand)
        if is_lit:
            self.assembly.append(("PUSH", val))
        else:
            self.assembly.append(("LOAD", str(operand)))

    def generate(self, instructions: List[TACInstruction]) -> List[Tuple[str, ...]]:
        self.assembly = []
        first_function = next(
            (i for i, inst in enumerate(instructions) if inst.op == "FUNC_BEGIN"),
            len(instructions),
        )
        global_names = list(dict.fromkeys(
            inst.result
            for inst in instructions[:first_function]
            if inst.op in ("ASSIGN", "ARR_ALLOC") and isinstance(inst.result, str)
        ))
        if global_names:
            self.assembly.extend(("GLOBAL", name) for name in global_names)
            self.assembly.append(("FUNC", "__globals_init"))

        # Collect function parameter declarations per function so we bind them in reverse stack order
        idx = 0
        n = len(instructions)

        while idx < n:
            if idx == first_function and global_names:
                self.assembly.append(("END_FUNC", "__globals_init"))
            inst = instructions[idx]

            if inst.op == "FUNC_BEGIN":
                self.assembly.append(("FUNC", inst.arg1))
                params: List[str] = []
                idx += 1
                while idx < n and instructions[idx].op == "PARAM_DECL":
                    params.append(instructions[idx].arg1)
                    idx += 1
                for p in reversed(params):
                    self.assembly.append(("PARAM_BIND", p))
                continue

            if inst.op == "FUNC_END":
                self.assembly.append(("END_FUNC", inst.arg1))
            elif inst.op == "LABEL":
                self.assembly.append(("LABEL", inst.arg1))
            elif inst.op == "GOTO":
                self.assembly.append(("JMP", inst.arg1))
            elif inst.op == "IF_FALSE":
                self._emit_push(inst.arg1)
                self.assembly.append(("JZ", inst.arg2))
            elif inst.op == "ASSIGN":
                self._emit_push(inst.arg1)
                self.assembly.append(("STORE", inst.result))
            elif inst.op == "UNARY":
                self._emit_push(inst.arg2)
                if inst.arg1 == "-":
                    self.assembly.append(("NEG",))
                elif inst.arg1 == "!":
                    self.assembly.append(("NOT",))
                self.assembly.append(("STORE", inst.result))
            elif inst.op == "BINOP":
                op, right = inst.arg2
                self._emit_push(inst.arg1)
                self._emit_push(right)
                self.assembly.append((BINOP_TO_OPCODE[op],))
                self.assembly.append(("STORE", inst.result))
            elif inst.op == "ARG":
                if isinstance(inst.arg1, str) and inst.arg1.startswith("&"):
                    self.assembly.append(("PUSH_REF", inst.arg1[1:]))
                else:
                    self._emit_push(inst.arg1)
            elif inst.op == "CALL":
                self.assembly.append(("CALL", inst.arg1, inst.arg2))
                if inst.result:
                    self.assembly.append(("STORE", inst.result))
            elif inst.op == "RETURN":
                if inst.arg1 is not None:
                    self._emit_push(inst.arg1)
                    self.assembly.append(("RET_VAL",))
                else:
                    self.assembly.append(("RET",))
            elif inst.op == "PRINT":
                self._emit_push(inst.arg1)
                self.assembly.append(("PRINT",))
            elif inst.op == "PRINT_FMT":
                for arg in inst.arg2:
                    self._emit_push(arg)
                self.assembly.append(("PRINT_FMT", inst.arg1, len(inst.arg2)))
            elif inst.op == "PRINT_NL":
                self.assembly.append(("PRINT_NL",))
            elif inst.op == "INPUT":
                self.assembly.append(("INPUT", inst.result))
            elif inst.op == "ARR_ALLOC":
                self._emit_push(inst.arg1)
                self.assembly.append(("ARR_ALLOC", inst.result))
            elif inst.op == "ARR_LOAD":
                self._emit_push(inst.arg2)
                self.assembly.append(("ARR_LOAD", inst.arg1))
                self.assembly.append(("STORE", inst.result))
            elif inst.op == "ARR_STORE":
                self._emit_push(inst.arg1)
                self._emit_push(inst.arg2)
                self.assembly.append(("ARR_STORE", inst.result))

            idx += 1

        return self.assembly

    @staticmethod
    def format_assembly(assembly: List[Tuple[str, ...]]) -> List[str]:
        lines: List[str] = []
        for instr in assembly:
            op = instr[0]
            if op in ("FUNC", "END_FUNC", "LABEL"):
                lines.append(f"{op} {instr[1]}:")
            elif op == "GLOBAL":
                lines.append(f"GLOBAL {instr[1]}")
            elif len(instr) == 1:
                lines.append(f"    {op}")
            else:
                args = ", ".join(repr(a) if isinstance(a, str) and " " in a else str(a) for a in instr[1:])
                lines.append(f"    {op} {args}")
        return lines
