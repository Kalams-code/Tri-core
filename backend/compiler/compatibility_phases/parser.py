"""Phase 2: Recursive-Descent Parser for C, C++, and Java."""

import ast
from typing import List, Dict, Any, Optional
from ..errors import CompilerException
from .ast_nodes import (
    ASTNode,
    Program,
    Param,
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

BASE_TYPES = {"int", "float", "double", "char", "void", "bool", "boolean", "String", "string"}
MODIFIERS = {"public", "private", "protected", "static", "const", "final"}


class Parser:
    """Recursive-descent parser producing a unified AST for C, C++, and Java."""

    def __init__(self, tokens: List[Dict[str, Any]], language: str = "c"):
        self.tokens = tokens
        self.language = language.lower()
        self.pos = 0

    def current(self) -> Dict[str, Any]:
        return self.tokens[self.pos]

    def peek(self, offset: int = 1) -> Dict[str, Any]:
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]

    def is_at_end(self) -> bool:
        return self.current()["type"] == "EOF"

    def advance(self) -> Dict[str, Any]:
        tok = self.current()
        if not self.is_at_end():
            self.pos += 1
        return tok

    def check(self, tok_type: str, value: Optional[str] = None) -> bool:
        tok = self.current()
        if tok["type"] != tok_type:
            return False
        if value is not None and tok["value"] != value:
            return False
        return True

    def match(self, tok_type: str, value: Optional[str] = None) -> Optional[Dict[str, Any]]:
        if self.check(tok_type, value):
            return self.advance()
        return None

    def expect(self, tok_type: str, value: Optional[str] = None, message: Optional[str] = None) -> Dict[str, Any]:
        tok = self.current()
        if self.check(tok_type, value):
            return self.advance()
        expected = f"'{value}'" if value else tok_type
        msg = message or f"Expected {expected}, got '{tok['value']}'"
        raise CompilerException("parser", msg, tok["line"], tok["column"])

    def error(self, message: str, tok: Optional[Dict[str, Any]] = None) -> CompilerException:
        t = tok or self.current()
        return CompilerException("parser", message, t["line"], t["column"])

    def _normalize_type(self, type_name: str) -> str:
        if type_name == "boolean":
            return "bool"
        if type_name == "String":
            return "string"
        if type_name == "double":
            return "float"
        return type_name

    def _skip_directives(self) -> None:
        while not self.is_at_end():
            if self.check("PREPROCESSOR"):
                self.advance()
            elif self.check("KEYWORD", "using"):
                # C++: using namespace std;
                while not self.is_at_end() and not self.check("SEPARATOR", ";"):
                    self.advance()
                self.expect("SEPARATOR", ";")
            elif self.check("KEYWORD", "import") or self.check("KEYWORD", "package"):
                while not self.is_at_end() and not self.check("SEPARATOR", ";"):
                    self.advance()
                self.expect("SEPARATOR", ";")
            else:
                break

    def _skip_modifiers(self) -> bool:
        is_static = False
        while self.current()["type"] == "KEYWORD" and self.current()["value"] in MODIFIERS:
            if self.current()["value"] == "static":
                is_static = True
            self.advance()
        return is_static

    def _is_type_start(self) -> bool:
        tok = self.current()
        return tok["type"] == "KEYWORD" and tok["value"] in BASE_TYPES

    def parse(self) -> Program:
        declarations: List[ASTNode] = []
        self._skip_directives()

        while not self.is_at_end():
            self._skip_directives()
            if self.is_at_end():
                break
            decl = self.parse_top_level()
            if isinstance(decl, list):
                declarations.extend(decl)
            else:
                declarations.append(decl)

        return Program(language=self.language, declarations=declarations, line=1, column=1)

    def parse_top_level(self) -> Any:
        is_static = self._skip_modifiers()

        if self.check("KEYWORD", "class"):
            return self.parse_class_decl()

        if self._is_type_start():
            type_tok = self.advance()
            var_type = self._normalize_type(type_tok["value"])

            # Check Java array type syntax: int[] x
            is_array_type = False
            if self.check("SEPARATOR", "["):
                self.advance()
                self.expect("SEPARATOR", "]")
                is_array_type = True

            name_tok = self.expect("IDENTIFIER", message="Expected identifier after type")
            if self.check("SEPARATOR", "("):
                return self.parse_function_decl(var_type, name_tok, is_static)
            return self.parse_var_or_array_decl(var_type, name_tok, is_array_type)

        raise self.error(f"Unexpected token '{self.current()['value']}' at top level")

    def parse_class_decl(self) -> ClassDecl:
        cls_tok = self.expect("KEYWORD", "class")
        name_tok = self.expect("IDENTIFIER", message="Expected class name")
        self.expect("SEPARATOR", "{")
        members: List[ASTNode] = []

        while not self.check("SEPARATOR", "}") and not self.is_at_end():
            if self.check("KEYWORD", "public") and self.peek()["value"] == ":":
                self.advance()
                self.advance()
                continue
            if self.check("KEYWORD", "private") and self.peek()["value"] == ":":
                self.advance()
                self.advance()
                continue
            member = self.parse_top_level()
            if isinstance(member, list):
                members.extend(member)
            else:
                members.append(member)

        self.expect("SEPARATOR", "}")
        # Optional trailing semicolon in C++ classes
        self.match("SEPARATOR", ";")
        return ClassDecl(name=name_tok["value"], members=members, line=cls_tok["line"], column=cls_tok["column"])

    def parse_function_decl(self, return_type: str, name_tok: Dict[str, Any], is_static: bool) -> FunctionDecl:
        self.expect("SEPARATOR", "(")
        params: List[Param] = []

        if not self.check("SEPARATOR", ")"):
            # Handle C's `void` parameter list: int main(void)
            if self.check("KEYWORD", "void") and self.peek()["value"] == ")":
                self.advance()
            else:
                while True:
                    if not self._is_type_start():
                        raise self.error("Expected parameter type")
                    p_type_tok = self.advance()
                    p_type = self._normalize_type(p_type_tok["value"])
                    is_arr = False
                    if self.check("SEPARATOR", "["):
                        self.advance()
                        self.expect("SEPARATOR", "]")
                        is_arr = True
                    p_name_tok = self.expect("IDENTIFIER", message="Expected parameter name")
                    if self.check("SEPARATOR", "["):
                        self.advance()
                        self.expect("SEPARATOR", "]")
                        is_arr = True
                    params.append(
                        Param(
                            var_type=p_type,
                            name=p_name_tok["value"],
                            is_array=is_arr,
                            line=p_type_tok["line"],
                            column=p_type_tok["column"],
                        )
                    )
                    if not self.match("SEPARATOR", ","):
                        break

        self.expect("SEPARATOR", ")")
        body = self.parse_block()
        return FunctionDecl(
            return_type=return_type,
            name=name_tok["value"],
            params=params,
            body=body,
            is_static=is_static,
            line=name_tok["line"],
            column=name_tok["column"],
        )

    def parse_var_or_array_decl(
        self,
        var_type: str,
        first_name: Dict[str, Any],
        is_array_type: bool = False,
        expect_semicolon: bool = True,
    ) -> List[ASTNode]:
        decls: List[ASTNode] = []
        name_tok = first_name

        while True:
            # C/C++ array syntax: int arr[5] or int arr[] = {1,2,3}
            if is_array_type or self.check("SEPARATOR", "["):
                size_expr: Optional[ASTNode] = None
                elements: Optional[List[ASTNode]] = None

                if self.match("SEPARATOR", "["):
                    if not self.check("SEPARATOR", "]"):
                        size_expr = self.parse_expression()
                    self.expect("SEPARATOR", "]")

                if self.match("OPERATOR", "="):
                    if self.match("KEYWORD", "new"):
                        # Java: new int[5]
                        if not self._is_type_start():
                            raise self.error("Expected type after 'new'")
                        self.advance()
                        self.expect("SEPARATOR", "[")
                        size_expr = self.parse_expression()
                        self.expect("SEPARATOR", "]")
                    elif self.match("SEPARATOR", "{"):
                        elements = []
                        if not self.check("SEPARATOR", "}"):
                            while True:
                                elements.append(self.parse_expression())
                                if not self.match("SEPARATOR", ","):
                                    break
                        self.expect("SEPARATOR", "}")
                    else:
                        raise self.error("Expected array initializer or 'new'")

                decls.append(
                    ArrayDecl(
                        var_type=var_type,
                        name=name_tok["value"],
                        size=size_expr,
                        elements=elements,
                        line=name_tok["line"],
                        column=name_tok["column"],
                    )
                )
            else:
                init_expr: Optional[ASTNode] = None
                if self.match("OPERATOR", "="):
                    init_expr = self.parse_expression()
                decls.append(
                    VarDecl(
                        var_type=var_type,
                        name=name_tok["value"],
                        initializer=init_expr,
                        line=name_tok["line"],
                        column=name_tok["column"],
                    )
                )

            if self.match("SEPARATOR", ","):
                name_tok = self.expect("IDENTIFIER", message="Expected variable name after ','")
            else:
                break

        if expect_semicolon:
            self.expect("SEPARATOR", ";")
        return decls

    def parse_block(self) -> Block:
        open_tok = self.expect("SEPARATOR", "{")
        stmts: List[ASTNode] = []
        while not self.check("SEPARATOR", "}") and not self.is_at_end():
            stmt = self.parse_statement()
            if isinstance(stmt, list):
                stmts.extend(stmt)
            elif stmt is not None:
                stmts.append(stmt)
        self.expect("SEPARATOR", "}")
        return Block(statements=stmts, line=open_tok["line"], column=open_tok["column"])

    def parse_statement(self) -> Any:
        if self.check("SEPARATOR", "{"):
            return self.parse_block()
        if self.check("KEYWORD", "if"):
            return self.parse_if()
        if self.check("KEYWORD", "while"):
            return self.parse_while()
        if self.check("KEYWORD", "for"):
            return self.parse_for()
        if self.check("KEYWORD", "return"):
            return self.parse_return()
        if self.check("KEYWORD", "break"):
            tok = self.advance()
            self.expect("SEPARATOR", ";")
            return BreakStmt(line=tok["line"], column=tok["column"])
        if self.check("KEYWORD", "continue"):
            tok = self.advance()
            self.expect("SEPARATOR", ";")
            return ContinueStmt(line=tok["line"], column=tok["column"])

        # I/O statements across C, C++, Java
        if self.check("KEYWORD", "printf") and self.peek()["value"] == "(":
            return self.parse_c_printf()
        if self.check("KEYWORD", "scanf") and self.peek()["value"] == "(":
            return self.parse_c_scanf()
        if self.check("KEYWORD", "scanf"):
            name_tok = self.advance()
            return ExprStmt(
                expr=CallExpr(callee=name_tok["value"], args=[], line=name_tok["line"], column=name_tok["column"]),
                line=name_tok["line"],
                column=name_tok["column"],
            )
        if self.check("KEYWORD", "cout") and self.peek()["value"] == "<<":
            return self.parse_cpp_cout()
        if self.check("KEYWORD", "cin") and self.peek()["value"] == ">>":
            return self.parse_cpp_cin()
        if self._is_java_print():
            return self.parse_java_print()
        if self.check("IDENTIFIER", "Scanner") and self.peek()["type"] == "IDENTIFIER":
            # Java: Scanner sc = new Scanner(System.in);
            while not self.is_at_end() and not self.check("SEPARATOR", ";"):
                self.advance()
            self.expect("SEPARATOR", ";")
            return None

        # Local variable declaration
        if self.current()["type"] == "KEYWORD" and self.current()["value"] in ("const", "final"):
            self.advance()
        if self._is_type_start():
            type_tok = self.advance()
            var_type = self._normalize_type(type_tok["value"])
            is_arr = False
            if self.check("SEPARATOR", "["):
                self.advance()
                self.expect("SEPARATOR", "]")
                is_arr = True
            name_tok = self.expect("IDENTIFIER", message="Expected variable name")
            return self.parse_var_or_array_decl(var_type, name_tok, is_arr)

        if self.match("SEPARATOR", ";"):
            return None

        expr = self.parse_expression()
        self.expect("SEPARATOR", ";")
        return ExprStmt(expr=expr, line=expr.line, column=expr.column)

    def _is_java_print(self) -> bool:
        return (
            self.check("IDENTIFIER", "System")
            and self.peek(1)["value"] == "."
            and self.peek(2)["value"] == "out"
            and self.peek(3)["value"] == "."
            and self.peek(4)["value"] in ("println", "print")
        )

    def parse_java_print(self) -> PrintStmt:
        sys_tok = self.advance()  # System
        self.expect("SEPARATOR", ".")
        self.expect("IDENTIFIER", "out")
        self.expect("SEPARATOR", ".")
        method_tok = self.advance()  # println or print
        newline = method_tok["value"] == "println"
        self.expect("SEPARATOR", "(")
        args: List[ASTNode] = []
        if not self.check("SEPARATOR", ")"):
            args.append(self.parse_expression())
        self.expect("SEPARATOR", ")")
        self.expect("SEPARATOR", ";")
        return PrintStmt(args=args, newline=newline, line=sys_tok["line"], column=sys_tok["column"])

    def parse_c_printf(self) -> PrintStmt:
        tok = self.advance()  # printf
        self.expect("SEPARATOR", "(")
        args: List[ASTNode] = []
        fmt_str: Optional[str] = None
        if not self.check("SEPARATOR", ")"):
            first = self.parse_expression()
            if isinstance(first, Literal) and first.literal_type == "string":
                fmt_str = first.value
            else:
                args.append(first)
            while self.match("SEPARATOR", ","):
                args.append(self.parse_expression())
        self.expect("SEPARATOR", ")")
        self.expect("SEPARATOR", ";")
        return PrintStmt(
            args=args,
            newline=False,
            format_str=fmt_str,
            line=tok["line"],
            column=tok["column"],
        )

    def parse_c_scanf(self) -> InputStmt:
        tok = self.advance()  # scanf
        self.expect("SEPARATOR", "(")
        format_expr = self.parse_expression()
        format_string = format_expr.value if isinstance(format_expr, Literal) and format_expr.literal_type == "string" else ""
        targets: List[ASTNode] = []
        while self.match("SEPARATOR", ","):
            is_address = self.match("OPERATOR", "&") is not None
            name_tok = self.expect("IDENTIFIER", message="Expected variable name in scanf")
            if self.match("SEPARATOR", "["):
                idx = self.parse_expression()
                self.expect("SEPARATOR", "]")
                targets.append(
                    ArrayAccessExpr(
                        name=name_tok["value"],
                        index=idx,
                        line=name_tok["line"],
                        column=name_tok["column"],
                    )
                )
            else:
                targets.append(
                    Identifier(name=name_tok["value"], line=name_tok["line"], column=name_tok["column"])
                )
            if not is_address and not format_string:
                raise self.error("Expected scanf format string", tok)
        self.expect("SEPARATOR", ")")
        self.expect("SEPARATOR", ";")
        return InputStmt(targets=targets, line=tok["line"], column=tok["column"])

    def parse_cpp_cout(self) -> PrintStmt:
        tok = self.advance()  # cout
        args: List[ASTNode] = []
        newline = False
        while self.match("OPERATOR", "<<"):
            if self.match("KEYWORD", "endl"):
                newline = True
            else:
                args.append(self.parse_expression())
        self.expect("SEPARATOR", ";")
        return PrintStmt(args=args, newline=newline, line=tok["line"], column=tok["column"])

    def parse_cpp_cin(self) -> InputStmt:
        tok = self.advance()  # cin
        targets: List[ASTNode] = []
        while self.match("OPERATOR", ">>"):
            name_tok = self.expect("IDENTIFIER", message="Expected variable in cin")
            if self.match("SEPARATOR", "["):
                idx = self.parse_expression()
                self.expect("SEPARATOR", "]")
                targets.append(
                    ArrayAccessExpr(
                        name=name_tok["value"],
                        index=idx,
                        line=name_tok["line"],
                        column=name_tok["column"],
                    )
                )
            else:
                targets.append(
                    Identifier(name=name_tok["value"], line=name_tok["line"], column=name_tok["column"])
                )
        self.expect("SEPARATOR", ";")
        return InputStmt(targets=targets, line=tok["line"], column=tok["column"])

    def parse_if(self) -> IfStmt:
        tok = self.expect("KEYWORD", "if")
        self.expect("SEPARATOR", "(")
        cond = self.parse_expression()
        self.expect("SEPARATOR", ")")
        then_branch = self.parse_statement()
        else_branch = None
        if self.match("KEYWORD", "else"):
            else_branch = self.parse_statement()
        return IfStmt(condition=cond, then_branch=then_branch, else_branch=else_branch, line=tok["line"], column=tok["column"])

    def parse_while(self) -> WhileStmt:
        tok = self.expect("KEYWORD", "while")
        self.expect("SEPARATOR", "(")
        cond = self.parse_expression()
        self.expect("SEPARATOR", ")")
        body = self.parse_statement()
        return WhileStmt(condition=cond, body=body, line=tok["line"], column=tok["column"])

    def parse_for(self) -> ForStmt:
        tok = self.expect("KEYWORD", "for")
        self.expect("SEPARATOR", "(")

        init: Optional[ASTNode] = None
        if not self.match("SEPARATOR", ";"):
            if self._is_type_start():
                type_tok = self.advance()
                var_type = self._normalize_type(type_tok["value"])
                name_tok = self.expect("IDENTIFIER")
                decls = self.parse_var_or_array_decl(var_type, name_tok, expect_semicolon=False)
                init = decls[0] if len(decls) == 1 else Block(statements=decls, line=type_tok["line"], column=type_tok["column"])
                self.expect("SEPARATOR", ";")
            else:
                init = self.parse_expression()
                self.expect("SEPARATOR", ";")

        cond: Optional[ASTNode] = None
        if not self.check("SEPARATOR", ";"):
            cond = self.parse_expression()
        self.expect("SEPARATOR", ";")

        update: Optional[ASTNode] = None
        if not self.check("SEPARATOR", ")"):
            update = self.parse_expression()
        self.expect("SEPARATOR", ")")

        body = self.parse_statement()
        return ForStmt(init=init, condition=cond, update=update, body=body, line=tok["line"], column=tok["column"])

    def parse_return(self) -> ReturnStmt:
        tok = self.expect("KEYWORD", "return")
        val: Optional[ASTNode] = None
        if not self.check("SEPARATOR", ";"):
            val = self.parse_expression()
        self.expect("SEPARATOR", ";")
        return ReturnStmt(value=val, line=tok["line"], column=tok["column"])

    # --- Expressions ---

    def parse_expression(self) -> ASTNode:
        return self.parse_assignment()

    def parse_assignment(self) -> ASTNode:
        expr = self.parse_or()
        if self.current()["type"] == "OPERATOR" and self.current()["value"] in ("=", "+=", "-=", "*=", "/=", "%="):
            op_tok = self.advance()
            rhs = self.parse_assignment()
            if isinstance(expr, Identifier):
                return AssignExpr(name=expr.name, op=op_tok["value"], value=rhs, line=op_tok["line"], column=op_tok["column"])
            if isinstance(expr, ArrayAccessExpr):
                return ArrayAssignExpr(
                    name=expr.name,
                    index=expr.index,
                    op=op_tok["value"],
                    value=rhs,
                    line=op_tok["line"],
                    column=op_tok["column"],
                )
            raise self.error("Invalid assignment target", op_tok)
        return expr

    def parse_or(self) -> ASTNode:
        expr = self.parse_and()
        while self.match("OPERATOR", "||"):
            op_tok = self.tokens[self.pos - 1]
            right = self.parse_and()
            expr = BinaryExpr(left=expr, op="||", right=right, line=op_tok["line"], column=op_tok["column"])
        return expr

    def parse_and(self) -> ASTNode:
        expr = self.parse_equality()
        while self.match("OPERATOR", "&&"):
            op_tok = self.tokens[self.pos - 1]
            right = self.parse_equality()
            expr = BinaryExpr(left=expr, op="&&", right=right, line=op_tok["line"], column=op_tok["column"])
        return expr

    def parse_equality(self) -> ASTNode:
        expr = self.parse_relational()
        while self.current()["type"] == "OPERATOR" and self.current()["value"] in ("==", "!="):
            op_tok = self.advance()
            right = self.parse_relational()
            expr = BinaryExpr(left=expr, op=op_tok["value"], right=right, line=op_tok["line"], column=op_tok["column"])
        return expr

    def parse_relational(self) -> ASTNode:
        expr = self.parse_additive()
        while self.current()["type"] == "OPERATOR" and self.current()["value"] in ("<", "<=", ">", ">="):
            op_tok = self.advance()
            right = self.parse_additive()
            expr = BinaryExpr(left=expr, op=op_tok["value"], right=right, line=op_tok["line"], column=op_tok["column"])
        return expr

    def parse_additive(self) -> ASTNode:
        expr = self.parse_multiplicative()
        while self.current()["type"] == "OPERATOR" and self.current()["value"] in ("+", "-"):
            op_tok = self.advance()
            right = self.parse_multiplicative()
            expr = BinaryExpr(left=expr, op=op_tok["value"], right=right, line=op_tok["line"], column=op_tok["column"])
        return expr

    def parse_multiplicative(self) -> ASTNode:
        expr = self.parse_unary()
        while self.current()["type"] == "OPERATOR" and self.current()["value"] in ("*", "/", "%"):
            op_tok = self.advance()
            right = self.parse_unary()
            expr = BinaryExpr(left=expr, op=op_tok["value"], right=right, line=op_tok["line"], column=op_tok["column"])
        return expr

    def parse_unary(self) -> ASTNode:
        if self.current()["type"] == "OPERATOR" and self.current()["value"] in ("!", "-", "+", "&"):
            op_tok = self.advance()
            operand = self.parse_unary()
            return UnaryExpr(op=op_tok["value"], operand=operand, line=op_tok["line"], column=op_tok["column"])
        if self.current()["type"] == "OPERATOR" and self.current()["value"] in ("++", "--"):
            op_tok = self.advance()
            target = self.expect("IDENTIFIER", message="Expected identifier after prefix operator")
            return UpdateExpr(name=target["value"], op=op_tok["value"], prefix=True, line=op_tok["line"], column=op_tok["column"])
        return self.parse_postfix()

    def parse_postfix(self) -> ASTNode:
        expr = self.parse_primary()
        while True:
            if self.match("SEPARATOR", "("):
                if not isinstance(expr, Identifier):
                    raise self.error("Function call target must be an identifier")
                args: List[ASTNode] = []
                if not self.check("SEPARATOR", ")"):
                    while True:
                        args.append(self.parse_expression())
                        if not self.match("SEPARATOR", ","):
                            break
                self.expect("SEPARATOR", ")")
                expr = CallExpr(callee=expr.name, args=args, line=expr.line, column=expr.column)
            elif (
                self.language == "java"
                and isinstance(expr, Identifier)
                and self.match("SEPARATOR", ".")
            ):
                method_tok = self.expect("IDENTIFIER", message="Expected method name after '.'")
                mname = method_tok["value"]
                type_map = {
                    "nextInt": "int",
                    "nextDouble": "float",
                    "nextFloat": "float",
                    "next": "string",
                    "nextLine": "string",
                }
                self.expect("SEPARATOR", "(")
                if mname in type_map:
                    self.expect("SEPARATOR", ")")
                    expr = InputExpr(target_type=type_map[mname], line=expr.line, column=expr.column)
                elif mname in ("equals", "equalsIgnoreCase"):
                    argument = self.parse_expression()
                    self.expect("SEPARATOR", ")")
                    expr = CallExpr(
                        callee=f"__string_{mname}",
                        args=[expr, argument],
                        line=method_tok["line"],
                        column=method_tok["column"],
                    )
                else:
                    raise self.error(f"Unsupported Java method '{mname}'", method_tok)
            elif self.match("SEPARATOR", "["):
                if not isinstance(expr, Identifier):
                    raise self.error("Array subscript target must be an identifier")
                idx = self.parse_expression()
                self.expect("SEPARATOR", "]")
                expr = ArrayAccessExpr(name=expr.name, index=idx, line=expr.line, column=expr.column)
            elif self.current()["type"] == "OPERATOR" and self.current()["value"] in ("++", "--"):
                if not isinstance(expr, Identifier):
                    raise self.error("Increment/decrement target must be a variable")
                op_tok = self.advance()
                expr = UpdateExpr(name=expr.name, op=op_tok["value"], prefix=False, line=op_tok["line"], column=op_tok["column"])
            else:
                break
        return expr

    def parse_primary(self) -> ASTNode:
        tok = self.current()

        if tok["type"] == "NUMBER":
            self.advance()
            raw = tok["value"]
            if raw.startswith(("0x", "0X")):
                return Literal(value=int(raw, 16), literal_type="int", line=tok["line"], column=tok["column"])
            if "." in raw:
                return Literal(value=float(raw), literal_type="float", line=tok["line"], column=tok["column"])
            return Literal(value=int(raw), literal_type="int", line=tok["line"], column=tok["column"])

        if tok["type"] == "STRING":
            self.advance()
            unescaped = ast.literal_eval(tok["value"])
            return Literal(value=unescaped, literal_type="string", line=tok["line"], column=tok["column"])

        if tok["type"] == "CHAR":
            self.advance()
            unescaped = ast.literal_eval(tok["value"])
            return Literal(value=unescaped, literal_type="char", line=tok["line"], column=tok["column"])

        if tok["type"] == "KEYWORD" and tok["value"] in ("true", "false"):
            self.advance()
            return Literal(value=(tok["value"] == "true"), literal_type="bool", line=tok["line"], column=tok["column"])

        if tok["type"] in ("IDENTIFIER", "KEYWORD") and tok["value"] not in ("if", "else", "while", "for", "return", "break", "continue"):
            self.advance()
            return Identifier(name=tok["value"], line=tok["line"], column=tok["column"])

        if self.match("SEPARATOR", "("):
            expr = self.parse_expression()
            self.expect("SEPARATOR", ")")
            return expr

        raise self.error(f"Unexpected token '{tok['value']}' in expression", tok)
