"""Tri-Core Stack-Based Virtual Machine (VM)."""

import re
from typing import Any, Dict, List, Tuple
from .errors import CompilerException


class VirtualMachine:
    """Executes Tri-Core Stack VM Assembly instructions."""

    MAX_INSTRUCTIONS = 100_000

    def __init__(self, assembly: List[Tuple[str, ...]], stdin: str = ""):
        self.assembly = assembly
        self.stdin_tokens = stdin.split() if stdin.strip() else []
        self.stdin_idx = 0
        self.labels: Dict[str, int] = {}
        self.functions: Dict[str, int] = {}
        self.globals: Dict[str, Any] = {}
        self.stack: List[Any] = []
        self.frames: List[Dict[str, Any]] = []
        self.call_stack: List[int] = []
        self.output: List[str] = []
        self.instructions_executed = 0

        for idx, instr in enumerate(assembly):
            if instr[0] == "GLOBAL":
                self.globals[instr[1]] = 0
            elif instr[0] == "LABEL":
                self.labels[instr[1]] = idx
            elif instr[0] == "FUNC":
                self.functions[instr[1]] = idx

    def _current_frame(self) -> Dict[str, Any]:
        return self.frames[-1]

    def _load_variable(self, name: str) -> Any:
        frame = self._current_frame()
        if name in frame:
            return frame[name]
        if name in self.globals:
            return self.globals[name]
        raise CompilerException("runtime", f"Uninitialized variable '{name}'", 1)

    def _store_variable(self, name: str, value: Any) -> None:
        if name in self.globals:
            self.globals[name] = value
        else:
            self._current_frame()[name] = value

    def _load_array(self, name: str) -> List[Any]:
        value = self._load_variable(name)
        if not isinstance(value, list):
            raise CompilerException("runtime", f"Variable '{name}' is not an array", 1)
        return value

    def _next_input(self) -> Any:
        if self.stdin_idx >= len(self.stdin_tokens):
            raise CompilerException(
                "runtime",
                "INPUT_REQUIRED: Program is waiting for input (scanf / cin / Scanner).",
                1,
            )
        raw = self.stdin_tokens[self.stdin_idx]
        self.stdin_idx += 1
        try:
            return int(raw)
        except ValueError:
            try:
                return float(raw)
            except ValueError:
                return raw

    @staticmethod
    def _c_string(value: Any) -> str:
        if isinstance(value, list):
            chars = []
            for item in value:
                if item in (0, "\0", None):
                    break
                chars.append(chr(item) if isinstance(item, int) else str(item))
            return "".join(chars)
        return str(value)

    def _scanf(self, args: List[Any]) -> int:
        if not args or not isinstance(args[0], str):
            raise CompilerException("runtime", "scanf requires a format string", 1)
        conversions = list(re.finditer(r"%(?:([0-9]+))?([diufsc])", args[0]))
        assigned = 0
        for conversion, target in zip(conversions, args[1:]):
            if self.stdin_idx >= len(self.stdin_tokens):
                if assigned == 0:
                    raise CompilerException(
                        "runtime",
                        "INPUT_REQUIRED: Program is waiting for input (scanf / cin / Scanner).",
                        1,
                    )
                break

            raw = self.stdin_tokens[self.stdin_idx]
            spec = conversion.group(2)
            width = int(conversion.group(1)) if conversion.group(1) else None
            try:
                if spec in "diu":
                    value: Any = int(raw, 10)
                elif spec == "f":
                    value = float(raw)
                elif spec == "c":
                    value = raw[0]
                else:
                    value = raw[:width] if width else raw
            except (ValueError, IndexError):
                break
            self.stdin_idx += 1

            if isinstance(target, tuple) and target and target[0] == "ref":
                self._store_variable(target[1], value)
            elif isinstance(target, list):
                target[:] = [0] * len(target)
                for idx, char in enumerate(str(value)[: max(0, len(target) - 1)]):
                    target[idx] = char
            else:
                raise CompilerException("runtime", "scanf target must be an address or character array", 1)
            assigned += 1
        return assigned

    @staticmethod
    def _format_val(val: Any) -> str:
        if isinstance(val, bool):
            return "true" if val else "false"
        return str(val)

    @staticmethod
    def _format_printf(fmt: str, args: List[Any]) -> str:
        arg_idx = 0
        pattern = re.compile(r"%(?:\.(\d+))?([dfsc%])")

        def repl(match: re.Match) -> str:
            nonlocal arg_idx
            prec, spec = match.group(1), match.group(2)
            if spec == "%":
                return "%"
            if arg_idx >= len(args):
                return match.group(0)
            val = args[arg_idx]
            arg_idx += 1
            if spec == "d":
                return str(int(val))
            if spec == "f":
                fval = float(val)
                return f"{fval:.{int(prec)}f}" if prec is not None else f"{fval:f}"
            if spec == "c":
                return chr(val) if isinstance(val, int) else str(val)
            return VirtualMachine._c_string(val)

        return pattern.sub(repl, fmt)

    def run(self) -> Dict[str, Any]:
        if "main" not in self.functions:
            raise CompilerException("runtime", "Entry point 'main' not found in assembly", 1)

        has_global_init = "__globals_init" in self.functions
        ip = self.functions["__globals_init"] + 1 if has_global_init else self.functions["main"] + 1
        self.frames.append({})
        self.call_stack.append(-2 if has_global_init else -1)

        while 0 <= ip < len(self.assembly):
            self.instructions_executed += 1
            if self.instructions_executed > self.MAX_INSTRUCTIONS:
                raise CompilerException(
                    "runtime",
                    f"Execution limit exceeded ({self.MAX_INSTRUCTIONS} instructions) — possible infinite loop",
                    1,
                )

            instr = self.assembly[ip]
            op = instr[0]

            if op in ("LABEL", "FUNC", "GLOBAL"):
                ip += 1
            elif op == "END_FUNC":
                if self.call_stack:
                    ret_ip = self.call_stack.pop()
                    self.frames.pop()
                    if ret_ip == -2:
                        self.frames.append({})
                        self.call_stack.append(-1)
                        ip = self.functions["main"] + 1
                        continue
                    if ret_ip == -1:
                        break
                    ip = ret_ip
                else:
                    break
            elif op == "PARAM_BIND":
                val = self.stack.pop() if self.stack else []
                self._current_frame()[instr[1]] = val
                ip += 1
            elif op == "PUSH":
                self.stack.append(instr[1])
                ip += 1
            elif op == "PUSH_REF":
                self.stack.append(("ref", instr[1]))
                ip += 1
            elif op == "LOAD":
                self.stack.append(self._load_variable(instr[1]))
                ip += 1
            elif op == "STORE":
                self._store_variable(instr[1], self.stack.pop())
                ip += 1
            elif op == "NEG":
                self.stack.append(-self.stack.pop())
                ip += 1
            elif op == "NOT":
                self.stack.append(not bool(self.stack.pop()))
                ip += 1
            elif op in ("ADD", "SUB", "MUL", "DIV", "MOD", "EQ", "NE", "LT", "LE", "GT", "GE", "AND", "OR"):
                b = self.stack.pop()
                a = self.stack.pop()
                self.stack.append(self._exec_binop(op, a, b))
                ip += 1
            elif op == "JMP":
                ip = self.labels[instr[1]]
            elif op == "JZ":
                cond = self.stack.pop()
                if not bool(cond):
                    ip = self.labels[instr[1]]
                else:
                    ip += 1
            elif op == "CALL":
                fn_name = instr[1]
                if fn_name in ("__string_equals", "__string_equalsIgnoreCase"):
                    argc = int(instr[2])
                    if argc != 2 or len(self.stack) < 2:
                        raise CompilerException("runtime", "String comparison requires two arguments", 1)
                    right = str(self.stack.pop())
                    left = str(self.stack.pop())
                    if fn_name == "__string_equalsIgnoreCase":
                        left, right = left.casefold(), right.casefold()
                    self.stack.append(left == right)
                    ip += 1
                    continue
                if fn_name == "scanf":
                    argc = int(instr[2])
                    if len(self.stack) < argc:
                        raise CompilerException("runtime", "Invalid scanf call arguments", 1)
                    args = [self.stack.pop() for _ in range(argc)]
                    args.reverse()
                    self.stack.append(self._scanf(args))
                    ip += 1
                    continue
                if fn_name == "strcmp":
                    argc = int(instr[2])
                    if argc != 2 or len(self.stack) < 2:
                        raise CompilerException("runtime", "Function 'strcmp' requires two arguments", 1)
                    right = self._c_string(self.stack.pop())
                    left = self._c_string(self.stack.pop())
                    self.stack.append(0 if left == right else (-1 if left < right else 1))
                    ip += 1
                    continue
                if fn_name not in self.functions:
                    raise CompilerException("runtime", f"Undefined function '{fn_name}'", 1)
                self.call_stack.append(ip + 1)
                self.frames.append({})
                ip = self.functions[fn_name] + 1
            elif op == "RET_VAL":
                ret_val = self.stack.pop()
                ret_ip = self.call_stack.pop()
                self.frames.pop()
                if ret_ip == -1:
                    break
                self.stack.append(ret_val)
                ip = ret_ip
            elif op == "RET":
                ret_ip = self.call_stack.pop()
                self.frames.pop()
                if ret_ip == -1:
                    break
                ip = ret_ip
            elif op == "PRINT":
                val = self.stack.pop()
                self.output.append(self._format_val(val))
                ip += 1
            elif op == "PRINT_FMT":
                fmt, argc = instr[1], instr[2]
                args = [self.stack.pop() for _ in range(argc)]
                args.reverse()
                self.output.append(self._format_printf(fmt, args))
                ip += 1
            elif op == "PRINT_NL":
                self.output.append("\n")
                ip += 1
            elif op == "INPUT":
                self._store_variable(instr[1], self._next_input())
                ip += 1
            elif op == "ARR_ALLOC":
                size = int(self.stack.pop())
                if size < 0 or size > 10_000:
                    raise CompilerException("runtime", f"Invalid array size: {size}", 1)
                self._store_variable(instr[1], [0] * size)
                ip += 1
            elif op == "ARR_LOAD":
                idx = int(self.stack.pop())
                arr = self._load_array(instr[1])
                if idx < 0 or idx >= len(arr):
                    raise CompilerException("runtime", f"Array index {idx} out of bounds (len={len(arr)})", 1)
                self.stack.append(arr[idx])
                ip += 1
            elif op == "ARR_STORE":
                val = self.stack.pop()
                idx = int(self.stack.pop())
                arr = self._load_array(instr[1])
                if idx < 0 or idx >= len(arr):
                    raise CompilerException("runtime", f"Array index {idx} out of bounds (len={len(arr)})", 1)
                arr[idx] = val
                ip += 1
            else:
                raise CompilerException("runtime", f"Unknown VM opcode '{op}'", 1)

        return {
            "output": "".join(self.output),
            "instructions_executed": self.instructions_executed,
        }

    @staticmethod
    def _exec_binop(op: str, a: Any, b: Any) -> Any:
        if op == "ADD":
            if isinstance(a, str) or isinstance(b, str):
                return f"{a}{b}"
            return a + b
        if op == "SUB":
            return a - b
        if op == "MUL":
            return a * b
        if op == "DIV":
            if b == 0:
                raise CompilerException("runtime", "Division by zero", 1)
            if isinstance(a, int) and isinstance(b, int) and not isinstance(a, bool):
                quotient = abs(a) // abs(b)
                return -quotient if (a < 0) != (b < 0) else quotient
            return a / b
        if op == "MOD":
            if b == 0:
                raise CompilerException("runtime", "Modulo by zero", 1)
            if isinstance(a, int) and isinstance(b, int) and not isinstance(a, bool):
                quotient = abs(a) // abs(b)
                quotient = -quotient if (a < 0) != (b < 0) else quotient
                return a - quotient * b
            return a % b
        if op == "EQ":
            return a == b
        if op == "NE":
            return a != b
        if op == "LT":
            return a < b
        if op == "LE":
            return a <= b
        if op == "GT":
            return a > b
        if op == "GE":
            return a >= b
        if op == "AND":
            return bool(a) and bool(b)
        if op == "OR":
            return bool(a) or bool(b)
        raise CompilerException("runtime", f"Unsupported binary op '{op}'", 1)
