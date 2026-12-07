"""Compiler diagnostics and error types for Tri-Core."""

from dataclasses import dataclass, asdict
from typing import Optional


@dataclass
class Diagnostic:
    phase: str
    message: str
    line: int = 1
    column: int = 1
    severity: str = "error"

    def to_dict(self) -> dict:
        return asdict(self)


class CompilerException(Exception):
    """Raised when a compiler phase encounters a fatal error."""

    def __init__(self, phase: str, message: str, line: int = 1, column: int = 1):
        super().__init__(f"[{phase}] Line {line}:{column} - {message}")
        self.diagnostic = Diagnostic(phase=phase, message=message, line=line, column=column)
