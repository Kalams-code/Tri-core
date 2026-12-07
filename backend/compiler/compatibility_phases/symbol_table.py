"""Scoped Symbol Table for Tri-Core Semantic Analysis."""

from dataclasses import dataclass, asdict
from typing import Dict, List, Optional
from ..errors import CompilerException


@dataclass
class Symbol:
    name: str
    kind: str  # variable, array, function, parameter, class
    data_type: str
    scope: str
    line: int
    params: Optional[List[str]] = None

    def to_dict(self) -> dict:
        d = asdict(self)
        if d["params"] is None:
            del d["params"]
        return d


class Scope:
    def __init__(self, name: str, parent: Optional["Scope"] = None):
        self.name = name
        self.parent = parent
        self.symbols: Dict[str, Symbol] = {}

    def define(self, sym: Symbol) -> None:
        if sym.name in self.symbols:
            raise CompilerException(
                "semantic",
                f"Redeclaration of '{sym.name}' in scope '{self.name}'",
                sym.line,
            )
        self.symbols[sym.name] = sym

    def resolve(self, name: str) -> Optional[Symbol]:
        if name in self.symbols:
            return self.symbols[name]
        if self.parent is not None:
            return self.parent.resolve(name)
        return None
