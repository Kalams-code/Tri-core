#include "ast.h"

#include <stdlib.h>
#include <string.h>

static char *copy_text(const char *text) {
    if (!text) return NULL;
    size_t length = strlen(text) + 1;
    char *copy = malloc(length);
    if (copy) memcpy(copy, text, length);
    return copy;
}

ASTNode *ast_create(const char *kind, const char *value, ASTNode *left, ASTNode *right) {
    ASTNode *node = calloc(1, sizeof(*node));
    if (!node) return NULL;
    node->kind = copy_text(kind);
    node->value = copy_text(value);
    node->left = left;
    node->right = right;
    return node;
}

void ast_destroy(ASTNode *node) {
    if (!node) return;
    ast_destroy(node->left);
    ast_destroy(node->right);
    free(node->kind);
    free(node->value);
    free(node);
}
