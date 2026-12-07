"""Phase 1: Lexical Analyzer (Scanner) for C, C++, and Java."""

import re
from typing import List, Dict, Any
from ..errors import CompilerException

COMMON_KEYWORDS = {
    "int", "float", "double", "char", "void", "bool",
    "if", "else", "while", "for", "return",
    "break", "continue", "true", "false",
}

LANGUAGE_KEYWORDS = {
    "c": COMMON_KEYWORDS | {"struct", "const", "sizeof", "printf", "scanf"},
    "cpp": COMMON_KEYWORDS | {
        "using", "namespace", "std", "cout", "cin", "endl",
        "string", "class", "public", "private", "const", "struct",
    },
    "java": COMMON_KEYWORDS | {
        "boolean", "String", "public", "private", "protected",
        "static", "class", "new", "import", "package", "final",
    },
}

TOKEN_SPECIFICATION = [
    ("COMMENT", r"//[^\n]*|/\*[\s\S]*?\*/"),
    ("PREPROCESSOR", r"#[ \t]*[a-zA-Z_][a-zA-Z0-9_]*[^\n]*"),
    ("STRING", r'"(?:\\.|[^"\\])*"'),
    ("CHAR", r"'(?:\\.|[^'\\])'"),
    ("NUMBER", r"0[xX][0-9a-fA-F]+|\d+\.\d+|\d+"),
    ("IDENTIFIER", r"[a-zA-Z_][a-zA-Z0-9_]*"),
    (
        "OPERATOR",
        r"::|->|<<|>>|\+=|-=|\*=|/=|%=|==|!=|<=|>=|\+\+|--|&&|\|\||[+\-*/%=<>!&|^~]",
    ),
    ("SEPARATOR", r"[(){}\[\];,.]"),
    ("SKIP", r"[ \t\r\n]+"),
    ("MISMATCH", r"."),
]

_PATTERN = re.compile(
    "|".join(f"(?P<{name}>{regex})" for name, regex in TOKEN_SPECIFICATION)
)


def _line_col(source: str, index: int) -> tuple[int, int]:
    line = source.count("\n", 0, index) + 1
    last_nl = source.rfind("\n", 0, index)
    col = index + 1 if last_nl == -1 else index - last_nl
    return line, col


def tokenize(source_code: str, language: str = "c") -> List[Dict[str, Any]]:
    """Tokenize source_code into a list of token dictionaries."""
    lang = language.lower()
    if lang not in LANGUAGE_KEYWORDS:
        raise CompilerException("lexer", f"Unsupported language: {language}", 1, 1)

    keywords = LANGUAGE_KEYWORDS[lang]
    tokens: List[Dict[str, Any]] = []

    for match in _PATTERN.finditer(source_code):
        token_type = match.lastgroup
        token_value = match.group()
        line, col = _line_col(source_code, match.start())

        if token_type in ("SKIP", "COMMENT"):
            continue

        if token_type == "MISMATCH":
            raise CompilerException(
                "lexer",
                f"Unexpected character {token_value!r}",
                line,
                col,
            )

        if token_type == "IDENTIFIER" and token_value in keywords:
            token_type = "KEYWORD"

        tokens.append(
            {
                "type": token_type,
                "value": token_value,
                "line": line,
                "column": col,
                "position": match.start(),
            }
        )

    tokens.append(
        {
            "type": "EOF",
            "value": "<EOF>",
            "line": source_code.count("\n") + 1,
            "column": 1,
            "position": len(source_code),
        }
    )
    return tokens


if __name__ == "__main__":
    sample = """
    #include <stdio.h>
    int main() {
        int a = 10;
        int b = 20;
        printf("%d\\n", a + b);
        return 0;
    }
    """
    for tok in tokenize(sample, "c"):
        print(tok)
