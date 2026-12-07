"""Phase 3: Semantic Analyzer & Type Checker."""

from typing import Dict, List, Optional, Any
from ..errors import CompilerException
from .symbol_table import Symbol, Scope
from .ast_nodes import (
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

NUMERIC_TYPES = {"int", "float", "char"}


class SemanticAnalyzer:
    """Walks the AST, builds the Symbol Table, and performs type & semantic checks."""

    def __init__(self, language: str = "c"):
        self.language = language.lower()
        self.global_scope = Scope("global")
        self.current_scope = self.global_scope
        self.symbol_records: List[Symbol] = []
        self.current_function: Optional[FunctionDecl] = None
        self.loop_depth = 0
        self.block_counter = 0

    def _define(self, sym: Symbol) -> None:
        self.current_scope.define(sym)
        self.symbol_records.append(sym)

    def _push_scope(self, name: str) -> None:
        self.current_scope = Scope(name, parent=self.current_scope)

    def _pop_scope(self) -> None:
        if self.current_scope.parent is not None:
            self.current_scope = self.current_scope.parent

    def analyze(self, program: Program) -> List[Dict[str, Any]]:
        # First pass: register top-level functions and classes
        has_main = False
        for decl in program.declarations:
            if isinstance(decl, FunctionDecl):
                if decl.name == "main":
                    has_main = True
                self._register_function(decl)
            elif isinstance(decl, ClassDecl):
                if any(isinstance(member, (VarDecl, ArrayDecl)) for member in decl.members):
                    raise CompilerException(
                        "semantic",
                        "Class fields are not supported; declare variables inside a method",
                        decl.line,
                    )
                self._define(
                    Symbol(
                        name=decl.name,
                        kind="class",
                        data_type="class",
                        scope=self.current_scope.name,
                        line=decl.line,
                    )
                )
                for member in decl.members:
                    if isinstance(member, FunctionDecl):
                        if member.name == "main":
                            has_main = True
                        self._register_function(member)

        if not has_main:
            raise CompilerException("semantic", "Program must define a 'main' entry function", 1, 1)

        # Second pass: analyze bodies & global variables
        for decl in program.declarations:
            self.visit(decl)

        return [s.to_dict() for s in self.symbol_records]

    def _register_function(self, fn: FunctionDecl) -> None:
        self._define(
            Symbol(
                name=fn.name,
                kind="function",
                data_type=fn.return_type,
                scope=self.current_scope.name,
                line=fn.line,
                params=[p.var_type for p in fn.params],
            )
        )

    def visit(self, node: ASTNode) -> str:
        method = getattr(self, f"visit_{node.__class__.__name__}", None)
        if method is None:
            raise CompilerException("semantic", f"Unsupported AST node: {node.__class__.__name__}", node.line)
        return method(node)

    def visit_ClassDecl(self, node: ClassDecl) -> str:
        self._push_scope(f"class:{node.name}")
        for member in node.members:
            self.visit(member)
        self._pop_scope()
        return "void"

    def visit_FunctionDecl(self, node: FunctionDecl) -> str:
        prev_fn = self.current_function
        self.current_function = node
        self._push_scope(f"func:{node.name}")

        for p in node.params:
            self._define(
                Symbol(
                    name=p.name,
                    kind="parameter",
                    data_type=f"{p.var_type}[]" if p.is_array else p.var_type,
                    scope=self.current_scope.name,
                    line=p.line,
                )
            )

        for stmt in node.body.statements:
            self.visit(stmt)

        self._pop_scope()
        self.current_function = prev_fn
        return node.return_type

    def visit_Block(self, node: Block) -> str:
        self.block_counter += 1
        self._push_scope(f"block:{self.block_counter}")
        for stmt in node.statements:
            self.visit(stmt)
        self._pop_scope()
        return "void"

    def visit_VarDecl(self, node: VarDecl) -> str:
        if node.initializer is not None:
            init_type = self.visit(node.initializer)
            self._check_assignable(node.var_type, init_type, node.line)

        self._define(
            Symbol(
                name=node.name,
                kind="variable",
                data_type=node.var_type,
                scope=self.current_scope.name,
                line=node.line,
            )
        )
        return node.var_type

    def visit_ArrayDecl(self, node: ArrayDecl) -> str:
        if node.size is not None:
            size_type = self.visit(node.size)
            if size_type != "int":
                raise CompilerException("semantic", f"Array size must be 'int', got '{size_type}'", node.line)
        if node.elements is not None:
            for elem in node.elements:
                elem_type = self.visit(elem)
                self._check_assignable(node.var_type, elem_type, elem.line)

        self._define(
            Symbol(
                name=node.name,
                kind="array",
                data_type=f"{node.var_type}[]",
                scope=self.current_scope.name,
                line=node.line,
            )
        )
        return f"{node.var_type}[]"

    def visit_IfStmt(self, node: IfStmt) -> str:
        if self.visit(node.condition) == "void":
            raise CompilerException("semantic", "Condition cannot use a void expression", node.line)
        self.visit(node.then_branch)
        if node.else_branch is not None:
            self.visit(node.else_branch)
        return "void"

    def visit_WhileStmt(self, node: WhileStmt) -> str:
        if self.visit(node.condition) == "void":
            raise CompilerException("semantic", "Condition cannot use a void expression", node.line)
        self.loop_depth += 1
        self.visit(node.body)
        self.loop_depth -= 1
        return "void"

    def visit_ForStmt(self, node: ForStmt) -> str:
        self.block_counter += 1
        self._push_scope(f"for:{self.block_counter}")
        if node.init is not None:
            self.visit(node.init)
        if node.condition is not None:
            if self.visit(node.condition) == "void":
                raise CompilerException("semantic", "Condition cannot use a void expression", node.line)
        if node.update is not None:
            self.visit(node.update)
        self.loop_depth += 1
        self.visit(node.body)
        self.loop_depth -= 1
        self._pop_scope()
        return "void"

    def visit_ReturnStmt(self, node: ReturnStmt) -> str:
        if self.current_function is None:
            raise CompilerException("semantic", "'return' outside of function", node.line)
        expected = self.current_function.return_type
        if node.value is None:
            if expected != "void":
                raise CompilerException(
                    "semantic",
                    f"Function '{self.current_function.name}' must return a '{expected}' value",
                    node.line,
                )
        else:
            if expected == "void":
                raise CompilerException(
                    "semantic",
                    f"Void function '{self.current_function.name}' cannot return a value",
                    node.line,
                )
            actual = self.visit(node.value)
            self._check_assignable(expected, actual, node.line)
        return "void"

    def visit_BreakStmt(self, node: BreakStmt) -> str:
        if self.loop_depth == 0:
            raise CompilerException("semantic", "'break' statement not within a loop", node.line)
        return "void"

    def visit_ContinueStmt(self, node: ContinueStmt) -> str:
        if self.loop_depth == 0:
            raise CompilerException("semantic", "'continue' statement not within a loop", node.line)
        return "void"

    def visit_PrintStmt(self, node: PrintStmt) -> str:
        for arg in node.args:
            if self.visit(arg) == "void":
                raise CompilerException("semantic", "Cannot print a void expression", arg.line)
        return "void"

    def visit_InputStmt(self, node: InputStmt) -> str:
        for target in node.targets:
            self.visit(target)
        return "void"

    def visit_InputExpr(self, node: InputExpr) -> str:
        return node.target_type

    def visit_ExprStmt(self, node: ExprStmt) -> str:
        return self.visit(node.expr)

    def visit_AssignExpr(self, node: AssignExpr) -> str:
        sym = self.current_scope.resolve(node.name)
        if sym is None:
            raise CompilerException("semantic", f"Undeclared variable '{node.name}'", node.line)
        if sym.kind == "array" or sym.kind == "function":
            raise CompilerException("semantic", f"Cannot assign directly to {sym.kind} '{node.name}'", node.line)
        val_type = self.visit(node.value)
        self._check_assignable(sym.data_type, val_type, node.line)
        return sym.data_type

    def visit_ArrayAssignExpr(self, node: ArrayAssignExpr) -> str:
        sym = self.current_scope.resolve(node.name)
        if sym is None:
            raise CompilerException("semantic", f"Undeclared array '{node.name}'", node.line)
        if not sym.data_type.endswith("[]"):
            raise CompilerException("semantic", f"'{node.name}' is not an array", node.line)
        idx_type = self.visit(node.index)
        if idx_type != "int":
            raise CompilerException("semantic", f"Array index must be 'int', got '{idx_type}'", node.line)
        elem_type = sym.data_type[:-2]
        val_type = self.visit(node.value)
        self._check_assignable(elem_type, val_type, node.line)
        return elem_type

    def visit_BinaryExpr(self, node: BinaryExpr) -> str:
        left_type = self.visit(node.left)
        right_type = self.visit(node.right)

        if node.op in ("&&", "||"):
            return "bool"
        if node.op in ("==", "!=", "<", "<=", ">", ">="):
            return "bool"
        if node.op == "+" and ("string" in (left_type, right_type)):
            return "string"
        if left_type in NUMERIC_TYPES and right_type in NUMERIC_TYPES:
            if "float" in (left_type, right_type):
                return "float"
            return "int"
        if left_type == "bool" and right_type == "bool":
            return "bool"
        raise CompilerException(
            "semantic",
            f"Incompatible types '{left_type}' and '{right_type}' for operator '{node.op}'",
            node.line,
        )

    def visit_UnaryExpr(self, node: UnaryExpr) -> str:
        op_type = self.visit(node.operand)
        if node.op == "&":
            return f"ref:{op_type}"
        if node.op == "!":
            return "bool"
        if op_type not in NUMERIC_TYPES:
            raise CompilerException("semantic", f"Unary '{node.op}' requires numeric operand, got '{op_type}'", node.line)
        return op_type

    def visit_UpdateExpr(self, node: UpdateExpr) -> str:
        sym = self.current_scope.resolve(node.name)
        if sym is None:
            raise CompilerException("semantic", f"Undeclared variable '{node.name}'", node.line)
        if sym.data_type not in NUMERIC_TYPES:
            raise CompilerException("semantic", f"Operator '{node.op}' requires numeric variable", node.line)
        return sym.data_type

    def visit_CallExpr(self, node: CallExpr) -> str:
        if node.callee in ("__string_equals", "__string_equalsIgnoreCase") and self.language == "java":
            if len(node.args) != 2:
                raise CompilerException("semantic", f"Method '{node.callee[2:]}' expects one argument", node.line)
            for arg in node.args:
                arg_type = self.visit(arg)
                if arg_type != "string":
                    raise CompilerException(
                        "semantic",
                        f"Method '{node.callee[2:]}' requires string values, got '{arg_type}'",
                        arg.line,
                    )
            return "bool"

        if node.callee == "scanf" and self.language in ("c", "cpp"):
            if len(node.args) < 2:
                raise CompilerException("semantic", "Function 'scanf' expects a format string and at least one target", node.line)
            if self.visit(node.args[0]) != "string":
                raise CompilerException("semantic", "Function 'scanf' format must be a string", node.args[0].line)
            for arg in node.args[1:]:
                arg_type = self.visit(arg)
                if not arg_type.startswith("ref:") and not arg_type.endswith("[]"):
                    raise CompilerException(
                        "semantic",
                        "scanf targets must be passed by address (for example, &value)",
                        arg.line,
                    )
            return "int"

        if node.callee == "strcmp" and self.language in ("c", "cpp"):
            if len(node.args) != 2:
                raise CompilerException("semantic", "Function 'strcmp' expects 2 argument(s)", node.line)
            for arg in node.args:
                arg_type = self.visit(arg)
                if arg_type != "string" and not arg_type.endswith("[]"):
                    raise CompilerException(
                        "semantic",
                        f"Function 'strcmp' expects string arguments, got '{arg_type}'",
                        arg.line,
                    )
            return "int"

        sym = self.current_scope.resolve(node.callee)
        if sym is None or sym.kind != "function":
            raise CompilerException("semantic", f"Undeclared function '{node.callee}'", node.line)
        expected_params = sym.params or []
        if len(node.args) != len(expected_params):
            raise CompilerException(
                "semantic",
                f"Function '{node.callee}' expects {len(expected_params)} argument(s), got {len(node.args)}",
                node.line,
            )
        for arg, expected_t in zip(node.args, expected_params):
            actual_t = self.visit(arg)
            self._check_assignable(expected_t, actual_t, arg.line)
        return sym.data_type

    def visit_ArrayAccessExpr(self, node: ArrayAccessExpr) -> str:
        sym = self.current_scope.resolve(node.name)
        if sym is None:
            raise CompilerException("semantic", f"Undeclared array '{node.name}'", node.line)
        if not sym.data_type.endswith("[]"):
            raise CompilerException("semantic", f"'{node.name}' is not an array", node.line)
        idx_type = self.visit(node.index)
        if idx_type != "int":
            raise CompilerException("semantic", f"Array index must be 'int', got '{idx_type}'", node.line)
        return sym.data_type[:-2]

    def visit_Literal(self, node: Literal) -> str:
        return node.literal_type

    def visit_Identifier(self, node: Identifier) -> str:
        sym = self.current_scope.resolve(node.name)
        if sym is None:
            raise CompilerException("semantic", f"Undeclared identifier '{node.name}'", node.line)
        return sym.data_type

    def _check_assignable(self, target: str, source: str, line: int) -> None:
        if target == source:
            return
        if target in NUMERIC_TYPES and source in NUMERIC_TYPES:
            return
        if target == "bool" and source == "int":
            return
        raise CompilerException(
            "semantic",
            f"Type mismatch: cannot assign '{source}' to '{target}'",
            line,
        )
