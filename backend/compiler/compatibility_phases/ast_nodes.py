"""Abstract Syntax Tree (AST) node definitions for Tri-Core."""

from dataclasses import dataclass, field, fields
from typing import Any, List, Optional


def _serialize(value: Any) -> Any:
    if isinstance(value, ASTNode):
        return value.to_dict()
    if isinstance(value, list):
        return [_serialize(v) for v in value]
    return value


@dataclass
class ASTNode:
    line: int = field(default=1, kw_only=True)
    column: int = field(default=1, kw_only=True)

    def to_dict(self) -> dict:
        data: dict[str, Any] = {"node": self.__class__.__name__, "line": self.line}
        for f in fields(self):
            if f.name in ("line", "column"):
                continue
            val = getattr(self, f.name)
            if val is not None:
                data[f.name] = _serialize(val)
        return data


@dataclass
class Program(ASTNode):
    language: str
    declarations: List[ASTNode]


@dataclass
class Param(ASTNode):
    var_type: str
    name: str
    is_array: bool = False


@dataclass
class FunctionDecl(ASTNode):
    return_type: str
    name: str
    params: List[Param]
    body: "Block"
    is_static: bool = False


@dataclass
class ClassDecl(ASTNode):
    name: str
    members: List[ASTNode]


@dataclass
class Block(ASTNode):
    statements: List[ASTNode]


@dataclass
class VarDecl(ASTNode):
    var_type: str
    name: str
    initializer: Optional[ASTNode] = None


@dataclass
class ArrayDecl(ASTNode):
    var_type: str
    name: str
    size: Optional[ASTNode] = None
    elements: Optional[List[ASTNode]] = None


@dataclass
class IfStmt(ASTNode):
    condition: ASTNode
    then_branch: ASTNode
    else_branch: Optional[ASTNode] = None


@dataclass
class WhileStmt(ASTNode):
    condition: ASTNode
    body: ASTNode


@dataclass
class ForStmt(ASTNode):
    init: Optional[ASTNode]
    condition: Optional[ASTNode]
    update: Optional[ASTNode]
    body: ASTNode


@dataclass
class ReturnStmt(ASTNode):
    value: Optional[ASTNode] = None


@dataclass
class BreakStmt(ASTNode):
    pass


@dataclass
class ContinueStmt(ASTNode):
    pass


@dataclass
class PrintStmt(ASTNode):
    args: List[ASTNode]
    newline: bool = True
    format_str: Optional[str] = None


@dataclass
class InputStmt(ASTNode):
    targets: List[ASTNode]


@dataclass
class InputExpr(ASTNode):
    target_type: str = "int"


@dataclass
class ExprStmt(ASTNode):
    expr: ASTNode


@dataclass
class AssignExpr(ASTNode):
    name: str
    op: str
    value: ASTNode


@dataclass
class ArrayAssignExpr(ASTNode):
    name: str
    index: ASTNode
    op: str
    value: ASTNode


@dataclass
class BinaryExpr(ASTNode):
    left: ASTNode
    op: str
    right: ASTNode


@dataclass
class UnaryExpr(ASTNode):
    op: str
    operand: ASTNode


@dataclass
class UpdateExpr(ASTNode):
    name: str
    op: str
    prefix: bool = False


@dataclass
class CallExpr(ASTNode):
    callee: str
    args: List[ASTNode]


@dataclass
class ArrayAccessExpr(ASTNode):
    name: str
    index: ASTNode


@dataclass
class Literal(ASTNode):
    value: Any
    literal_type: str


@dataclass
class Identifier(ASTNode):
    name: str
