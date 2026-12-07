"""Phase 4: Intermediate Code Generator (Three-Address Code / TAC)."""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple
from .compatibility_phases.ast_nodes import (
    ASTNode,
    Program,
    FunctionDecl,
    ClassDecl,
    Block,
    VarDecl,
    ArrayDecl,
    IfStmt,
    WhileStmt,
    ForStmt,
    ReturnStmt,
    BreakStmt,
    ContinueStmt,
    PrintStmt,
    InputStmt,
    InputExpr,
    ExprStmt,
    AssignExpr,
    ArrayAssignExpr,
    BinaryExpr,
    UnaryExpr,
    UpdateExpr,
    CallExpr,
    ArrayAccessExpr,
    Literal,
    Identifier,
)


@dataclass
class TACInstruction:
    op: str
    arg1: Any = None
    arg2: Any = None
    result: Any = None

    def format(self) -> str:
        if self.op == "FUNC_BEGIN":
            return f"FUNC {self.arg1}:"
        if self.op == "FUNC_END":
            return f"END_FUNC {self.arg1}"
        if self.op == "PARAM_DECL":
            return f"PARAM_DECL {self.arg1}"
        if self.op == "LABEL":
            return f"{self.arg1}:"
        if self.op == "GOTO":
            return f"goto {self.arg1}"
        if self.op == "IF_FALSE":
            return f"if_false {self.arg1} goto {self.arg2}"
        if self.op == "ASSIGN":
            return f"{self.result} = {self.arg1}"
        if self.op == "UNARY":
            return f"{self.result} = {self.arg1} {self.arg2}"
        if self.op == "BINOP":
            return f"{self.result} = {self.arg1} {self.arg2[0]} {self.arg2[1]}"
        if self.op == "ARG":
            return f"param {self.arg1}"
        if self.op == "CALL":
            if self.result:
                return f"{self.result} = call {self.arg1}, {self.arg2}"
            return f"call {self.arg1}, {self.arg2}"
        if self.op == "RETURN":
            return f"return {self.arg1}" if self.arg1 is not None else "return"
        if self.op == "PRINT":
            return f"print {self.arg1}"
        if self.op == "PRINT_FMT":
            return f"print_fmt {self.arg1!r}, {self.arg2}"
        if self.op == "PRINT_NL":
            return "print_nl"
        if self.op == "INPUT":
            return f"input -> {self.result}"
        if self.op == "ARR_ALLOC":
            return f"alloc {self.result}[{self.arg1}]"
        if self.op == "ARR_LOAD":
            return f"{self.result} = {self.arg1}[{self.arg2}]"
        if self.op == "ARR_STORE":
            return f"{self.result}[{self.arg1}] = {self.arg2}"
        return f"{self.op} {self.arg1} {self.arg2} {self.result}"


class IRGenerator:
    """Generates Three-Address Code (TAC) from a validated AST."""

    def __init__(self) -> None:
        self.instructions: List[TACInstruction] = []
        self.temp_count = 0
        self.label_count = 0
        self.loop_stack: List[Tuple[str, str]] = []  # (continue_label, break_label)
        self.scope_stack: List[Dict[str, str]] = [{}]
        self.name_counts: Dict[str, int] = {}
        self.function_returns: Dict[str, str] = {}

    def new_temp(self) -> str:
        t = f"t{self.temp_count}"
        self.temp_count += 1
        return t

    def new_label(self, prefix: str = "L") -> str:
        lbl = f"{prefix}{self.label_count}"
        self.label_count += 1
        return lbl

    def emit(self, op: str, arg1: Any = None, arg2: Any = None, result: Any = None) -> None:
        self.instructions.append(TACInstruction(op=op, arg1=arg1, arg2=arg2, result=result))

    def _push_scope(self) -> None:
        self.scope_stack.append({})

    def _pop_scope(self) -> None:
        self.scope_stack.pop()

    def _declare_var(self, name: str) -> str:
        count = self.name_counts.get(name, 0)
        self.name_counts[name] = count + 1
        unique = name if count == 0 else f"{name}_{count}"
        self.scope_stack[-1][name] = unique
        return unique

    def _resolve_var(self, name: str) -> str:
        for scope in reversed(self.scope_stack):
            if name in scope:
                return scope[name]
        return name

    @staticmethod
    def _format_const(val: Any, lit_type: str) -> str:
        if lit_type == "string":
            return repr(val)
        if lit_type == "char":
            return repr(val)
        if lit_type == "bool":
            return "true" if val else "false"
        return str(val)

    def generate(self, program: Program) -> List[TACInstruction]:
        for decl in program.declarations:
            functions = decl.members if isinstance(decl, ClassDecl) else [decl]
            for fn in functions:
                if isinstance(fn, FunctionDecl):
                    self.function_returns[fn.name] = fn.return_type
        for decl in program.declarations:
            if isinstance(decl, (VarDecl, ArrayDecl)):
                self.visit(decl)
        for decl in program.declarations:
            if not isinstance(decl, (VarDecl, ArrayDecl)):
                self.visit(decl)
        return self.instructions

    def visit(self, node: ASTNode) -> Any:
        method = getattr(self, f"visit_{node.__class__.__name__}")
        return method(node)

    def visit_ClassDecl(self, node: ClassDecl) -> None:
        for member in node.members:
            self.visit(member)

    def visit_FunctionDecl(self, node: FunctionDecl) -> None:
        self.emit("FUNC_BEGIN", arg1=node.name)
        self._push_scope()
        for p in node.params:
            ir_name = self._declare_var(p.name)
            self.emit("PARAM_DECL", arg1=ir_name)
        for stmt in node.body.statements:
            self.visit(stmt)
        # Ensure implicit return for void functions
        if not self.instructions or self.instructions[-1].op != "RETURN":
            self.emit("RETURN", arg1="0" if node.name == "main" else None)
        self._pop_scope()
        self.emit("FUNC_END", arg1=node.name)

    def visit_Block(self, node: Block) -> None:
        self._push_scope()
        for stmt in node.statements:
            self.visit(stmt)
        self._pop_scope()

    def visit_VarDecl(self, node: VarDecl) -> None:
        ir_name = self._declare_var(node.name)
        if node.initializer is not None:
            val = self.visit(node.initializer)
            self.emit("ASSIGN", arg1=val, result=ir_name)
        else:
            self.emit("ASSIGN", arg1="0", result=ir_name)

    def visit_ArrayDecl(self, node: ArrayDecl) -> None:
        ir_name = self._declare_var(node.name)
        if node.elements is not None:
            size = str(len(node.elements))
            self.emit("ARR_ALLOC", arg1=size, result=ir_name)
            for idx, elem in enumerate(node.elements):
                val = self.visit(elem)
                self.emit("ARR_STORE", arg1=str(idx), arg2=val, result=ir_name)
        elif node.size is not None:
            size_val = self.visit(node.size)
            self.emit("ARR_ALLOC", arg1=size_val, result=ir_name)

    def visit_IfStmt(self, node: IfStmt) -> None:
        cond_val = self.visit(node.condition)
        else_lbl = self.new_label("L_else_")
        end_lbl = self.new_label("L_endif_")

        if node.else_branch is not None:
            self.emit("IF_FALSE", arg1=cond_val, arg2=else_lbl)
            self.visit(node.then_branch)
            self.emit("GOTO", arg1=end_lbl)
            self.emit("LABEL", arg1=else_lbl)
            self.visit(node.else_branch)
            self.emit("LABEL", arg1=end_lbl)
        else:
            self.emit("IF_FALSE", arg1=cond_val, arg2=end_lbl)
            self.visit(node.then_branch)
            self.emit("LABEL", arg1=end_lbl)

    def visit_WhileStmt(self, node: WhileStmt) -> None:
        start_lbl = self.new_label("L_while_")
        end_lbl = self.new_label("L_endwhile_")
        self.emit("LABEL", arg1=start_lbl)
        cond_val = self.visit(node.condition)
        self.emit("IF_FALSE", arg1=cond_val, arg2=end_lbl)
        self.loop_stack.append((start_lbl, end_lbl))
        self.visit(node.body)
        self.loop_stack.pop()
        self.emit("GOTO", arg1=start_lbl)
        self.emit("LABEL", arg1=end_lbl)

    def visit_ForStmt(self, node: ForStmt) -> None:
        self._push_scope()
        if node.init is not None:
            self.visit(node.init)
        cond_lbl = self.new_label("L_for_cond_")
        update_lbl = self.new_label("L_for_upd_")
        end_lbl = self.new_label("L_endfor_")

        self.emit("LABEL", arg1=cond_lbl)
        if node.condition is not None:
            cond_val = self.visit(node.condition)
            self.emit("IF_FALSE", arg1=cond_val, arg2=end_lbl)

        self.loop_stack.append((update_lbl, end_lbl))
        self.visit(node.body)
        self.loop_stack.pop()

        self.emit("LABEL", arg1=update_lbl)
        if node.update is not None:
            self.visit(node.update)
        self.emit("GOTO", arg1=cond_lbl)
        self.emit("LABEL", arg1=end_lbl)
        self._pop_scope()

    def visit_ReturnStmt(self, node: ReturnStmt) -> None:
        val = self.visit(node.value) if node.value is not None else None
        self.emit("RETURN", arg1=val)

    def visit_BreakStmt(self, node: BreakStmt) -> None:
        _, break_lbl = self.loop_stack[-1]
        self.emit("GOTO", arg1=break_lbl)

    def visit_ContinueStmt(self, node: ContinueStmt) -> None:
        cont_lbl, _ = self.loop_stack[-1]
        self.emit("GOTO", arg1=cont_lbl)

    def visit_PrintStmt(self, node: PrintStmt) -> None:
        if node.format_str is not None:
            arg_vals = [self.visit(a) for a in node.args]
            self.emit("PRINT_FMT", arg1=node.format_str, arg2=arg_vals)
        else:
            for arg in node.args:
                val = self.visit(arg)
                self.emit("PRINT", arg1=val)
            if node.newline:
                self.emit("PRINT_NL")

    def visit_InputStmt(self, node: InputStmt) -> None:
        for target in node.targets:
            if isinstance(target, Identifier):
                ir_name = self._resolve_var(target.name)
                self.emit("INPUT", result=ir_name)
            elif isinstance(target, ArrayAccessExpr):
                idx_val = self.visit(target.index)
                tmp = self.new_temp()
                self.emit("INPUT", result=tmp)
                ir_name = self._resolve_var(target.name)
                self.emit("ARR_STORE", arg1=idx_val, arg2=tmp, result=ir_name)

    def visit_InputExpr(self, node: InputExpr) -> str:
        tmp = self.new_temp()
        self.emit("INPUT", result=tmp)
        return tmp

    def visit_ExprStmt(self, node: ExprStmt) -> Any:
        return self.visit(node.expr)

    def visit_AssignExpr(self, node: AssignExpr) -> str:
        ir_name = self._resolve_var(node.name)
        rhs = self.visit(node.value)
        if node.op == "=":
            self.emit("ASSIGN", arg1=rhs, result=ir_name)
        else:
            base_op = node.op[0]  # +, -, *, /, %
            tmp = self.new_temp()
            self.emit("BINOP", arg1=ir_name, arg2=(base_op, rhs), result=tmp)
            self.emit("ASSIGN", arg1=tmp, result=ir_name)
        return ir_name

    def visit_ArrayAssignExpr(self, node: ArrayAssignExpr) -> str:
        ir_name = self._resolve_var(node.name)
        idx = self.visit(node.index)
        rhs = self.visit(node.value)
        if node.op == "=":
            self.emit("ARR_STORE", arg1=idx, arg2=rhs, result=ir_name)
            return rhs
        base_op = node.op[0]
        cur = self.new_temp()
        self.emit("ARR_LOAD", arg1=ir_name, arg2=idx, result=cur)
        res = self.new_temp()
        self.emit("BINOP", arg1=cur, arg2=(base_op, rhs), result=res)
        self.emit("ARR_STORE", arg1=idx, arg2=res, result=ir_name)
        return res

    def visit_BinaryExpr(self, node: BinaryExpr) -> str:
        if node.op in ("&&", "||"):
            result = self.new_temp()
            right_label = self.new_label("L_logic_rhs_")
            end_label = self.new_label("L_logic_end_")
            self.emit("ASSIGN", arg1="false", result=result)
            left = self.visit(node.left)
            if node.op == "&&":
                self.emit("IF_FALSE", arg1=left, arg2=end_label)
                right = self.visit(node.right)
                self.emit("IF_FALSE", arg1=right, arg2=end_label)
                self.emit("ASSIGN", arg1="true", result=result)
            else:
                self.emit("IF_FALSE", arg1=left, arg2=right_label)
                self.emit("ASSIGN", arg1="true", result=result)
                self.emit("GOTO", arg1=end_label)
                self.emit("LABEL", arg1=right_label)
                right = self.visit(node.right)
                self.emit("IF_FALSE", arg1=right, arg2=end_label)
                self.emit("ASSIGN", arg1="true", result=result)
            self.emit("LABEL", arg1=end_label)
            return result

        left = self.visit(node.left)
        right = self.visit(node.right)
        res = self.new_temp()
        self.emit("BINOP", arg1=left, arg2=(node.op, right), result=res)
        return res

    def visit_UnaryExpr(self, node: UnaryExpr) -> str:
        if node.op == "&" and isinstance(node.operand, Identifier):
            return f"&{self._resolve_var(node.operand.name)}"
        operand = self.visit(node.operand)
        if node.op == "+":
            return operand
        res = self.new_temp()
        self.emit("UNARY", arg1=node.op, arg2=operand, result=res)
        return res

    def visit_UpdateExpr(self, node: UpdateExpr) -> str:
        ir_name = self._resolve_var(node.name)
        arith_op = "+" if node.op == "++" else "-"
        if node.prefix:
            tmp = self.new_temp()
            self.emit("BINOP", arg1=ir_name, arg2=(arith_op, "1"), result=tmp)
            self.emit("ASSIGN", arg1=tmp, result=ir_name)
            return ir_name
        old_val = self.new_temp()
        self.emit("ASSIGN", arg1=ir_name, result=old_val)
        tmp = self.new_temp()
        self.emit("BINOP", arg1=ir_name, arg2=(arith_op, "1"), result=tmp)
        self.emit("ASSIGN", arg1=tmp, result=ir_name)
        return old_val

    def visit_CallExpr(self, node: CallExpr) -> str:
        if node.callee == "scanf":
            arg_vals = [self.visit(arg) for arg in node.args]
            for value in arg_vals:
                self.emit("ARG", arg1=value)
            result = self.new_temp()
            self.emit("CALL", arg1=node.callee, arg2=len(arg_vals), result=result)
            return result
        arg_vals = [self.visit(a) for a in node.args]
        for v in arg_vals:
            self.emit("ARG", arg1=v)
        if self.function_returns.get(node.callee) == "void":
            self.emit("CALL", arg1=node.callee, arg2=len(arg_vals))
            return ""
        res = self.new_temp()
        self.emit("CALL", arg1=node.callee, arg2=len(arg_vals), result=res)
        return res

    def visit_ArrayAccessExpr(self, node: ArrayAccessExpr) -> str:
        ir_name = self._resolve_var(node.name)
        idx = self.visit(node.index)
        res = self.new_temp()
        self.emit("ARR_LOAD", arg1=ir_name, arg2=idx, result=res)
        return res

    def visit_Literal(self, node: Literal) -> str:
        return self._format_const(node.value, node.literal_type)

    def visit_Identifier(self, node: Identifier) -> str:
        return self._resolve_var(node.name)
