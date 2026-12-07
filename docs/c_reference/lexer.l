%option noyywrap
%{
#include <stdio.h>
%}
%%
[ \t\r\n]+  ;
[0-9]+      { printf("NUMBER(%s)\n", yytext); }
[a-zA-Z_][a-zA-Z0-9_]* { printf("IDENTIFIER(%s)\n", yytext); }
.           { printf("SYMBOL(%s)\n", yytext); }
%%
