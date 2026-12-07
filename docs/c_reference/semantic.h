#ifndef SEMANTIC_H
#define SEMANTIC_H

#include "ast.h"
#include "symtab.h"

int semantic_analyze(const ASTNode *root, Scope *global_scope);

#endif
