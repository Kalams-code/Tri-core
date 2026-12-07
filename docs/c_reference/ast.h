#ifndef AST_H
#define AST_H

typedef struct ASTNode {
    char *kind;
    char *value;
    struct ASTNode *left;
    struct ASTNode *right;
} ASTNode;

ASTNode *ast_create(const char *kind, const char *value, ASTNode *left, ASTNode *right);
void ast_destroy(ASTNode *node);

#endif
