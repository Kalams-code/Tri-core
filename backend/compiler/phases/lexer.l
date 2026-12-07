%option noyywrap nodefault
%{
#include <stddef.h>
#include <string.h>

extern const char *lexer_language;
void lexer_track(const char *text, size_t length);
int lexer_emit(const char *type, const char *text, size_t length);
void lexer_error(const char *text, size_t length);

#define YY_USER_ACTION lexer_track(yytext, (size_t)yyleng);

static int is_keyword(const char *word, size_t length) {
    static const char *common[] = {
        "int", "float", "double", "char", "void", "bool", "if", "else",
        "while", "for", "return", "break", "continue", "true", "false"
    };
    static const char *c_words[] = {"struct", "const", "sizeof", "printf", "scanf"};
    static const char *cpp_words[] = {
        "using", "namespace", "std", "cout", "cin", "endl", "string",
        "class", "public", "private", "const", "struct"
    };
    static const char *java_words[] = {
        "boolean", "String", "public", "private", "protected", "static",
        "class", "new", "import", "package", "final"
    };
    const char **extra = NULL;
    size_t extra_count = 0;

    if (strcmp(lexer_language, "c") == 0) {
        extra = c_words;
        extra_count = sizeof(c_words) / sizeof(c_words[0]);
    } else if (strcmp(lexer_language, "cpp") == 0) {
        extra = cpp_words;
        extra_count = sizeof(cpp_words) / sizeof(cpp_words[0]);
    } else if (strcmp(lexer_language, "java") == 0) {
        extra = java_words;
        extra_count = sizeof(java_words) / sizeof(java_words[0]);
    }

    for (size_t i = 0; i < sizeof(common) / sizeof(common[0]); ++i)
        if (strlen(common[i]) == length && memcmp(common[i], word, length) == 0) return 1;
    for (size_t i = 0; i < extra_count; ++i)
        if (strlen(extra[i]) == length && memcmp(extra[i], word, length) == 0) return 1;
    return 0;
}
%}

COMMENT       "//"[^\n]*|"/*"([^*]|\*+[^*/])*"*/"
PREPROCESSOR  \#[ \t]*[a-zA-Z_][a-zA-Z0-9_]*[^\n]*
STRING        \"(\\.|[^\"\\])*\"
CHAR          '(\\.|[^'\\])'
NUMBER        0[xX][0-9a-fA-F]+|[0-9]+\.[0-9]+|[0-9]+
IDENTIFIER    [a-zA-Z_][a-zA-Z0-9_]*
OPERATOR      "::"|"->"|"<<"|">>"|"+="|"-="|"*="|"/="|"%="|"=="|"!="|"<="|">="|"++"|"--"|"&&"|"||"|[+\-*/%=<>!&|^~]
SEPARATOR     [(){}\[\];,.]
SKIP          [ \t\r\n]+

%%

{COMMENT}       { }
{PREPROCESSOR}  { if (!lexer_emit("PREPROCESSOR", yytext, (size_t)yyleng)) yyterminate(); }
{STRING}        { if (!lexer_emit("STRING", yytext, (size_t)yyleng)) yyterminate(); }
{CHAR}          { if (!lexer_emit("CHAR", yytext, (size_t)yyleng)) yyterminate(); }
{NUMBER}        { if (!lexer_emit("NUMBER", yytext, (size_t)yyleng)) yyterminate(); }
{IDENTIFIER}    {
    const char *type = is_keyword(yytext, (size_t)yyleng) ? "KEYWORD" : "IDENTIFIER";
    if (!lexer_emit(type, yytext, (size_t)yyleng)) yyterminate();
}
{OPERATOR}      { if (!lexer_emit("OPERATOR", yytext, (size_t)yyleng)) yyterminate(); }
{SEPARATOR}     { if (!lexer_emit("SEPARATOR", yytext, (size_t)yyleng)) yyterminate(); }
{SKIP}          { }
.               { lexer_error(yytext, (size_t)yyleng); yyterminate(); }

%%
