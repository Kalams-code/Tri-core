%{
#include <stdio.h>
int yylex(void);
void yyerror(const char *message) { fprintf(stderr, "%s\n", message); }
%}
%token IDENTIFIER NUMBER
%%
program: /* TODO: add the language grammar */ ;
%%
int main(void) { return yyparse(); }
