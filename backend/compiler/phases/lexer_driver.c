#include <stdio.h>
#include <stdlib.h>
#include <string.h>

extern int yylex(void);
extern FILE *yyin;

const char *lexer_language = "c";
static unsigned long long byte_position = 0;
static unsigned int source_line = 1;
static unsigned int source_column = 1;
static unsigned long long token_position = 0;
static unsigned int token_line = 1;
static unsigned int token_column = 1;

void lexer_track(const char *text, size_t length) {
    token_position = byte_position;
    token_line = source_line;
    token_column = source_column;
    for (size_t i = 0; i < length; ++i) {
        unsigned char byte = (unsigned char)text[i];
        if (byte == '\n') {
            ++source_line;
            source_column = 1;
        } else if ((byte & 0xC0) != 0x80) {
            ++source_column;
        }
        ++byte_position;
    }
}

static void write_hex(const char *text, size_t length) {
    for (size_t i = 0; i < length; ++i) printf("%02x", (unsigned char)text[i]);
}

int lexer_emit(const char *type, const char *text, size_t length) {
    printf("%s\t%u\t%u\t%llu\t", type, token_line, token_column, token_position);
    write_hex(text, length);
    putchar('\n');
    return ferror(stdout) ? 0 : 1;
}

void lexer_error(const char *text, size_t length) {
    printf("ERROR\t%u\t%u\t%llu\t", token_line, token_column, token_position);
    write_hex(text, length);
    putchar('\n');
}

static void lexer_emit_eof(void) {
    token_position = byte_position;
    token_line = source_line;
    token_column = 1;
    lexer_emit("EOF", "<EOF>", 5);
}

int main(int argc, char **argv) {
    if (argc > 1) lexer_language = argv[1];
    yyin = stdin;
    yylex();
    if (!ferror(stdout)) lexer_emit_eof();
    return ferror(stdout) ? EXIT_FAILURE : EXIT_SUCCESS;
}
