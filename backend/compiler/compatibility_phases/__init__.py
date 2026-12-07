"""Core compiler construction phases: lexer, parser, ast_nodes, symbol_table, semantic, codegen."""

from .lexer import tokenize
from .parser import Parser
from .ast_nodes import ASTNode, Program
from .symbol_table import Symbol, Scope
from .semantic import SemanticAnalyzer
from .codegen import CodeGenerator

__all__ = [
    "tokenize",
    "Parser",
    "ASTNode",
    "Program",
    "Symbol",
    "Scope",
    "SemanticAnalyzer",
    "CodeGenerator",
]
