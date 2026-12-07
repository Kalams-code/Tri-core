#ifndef SYMTAB_H
#define SYMTAB_H

typedef struct Symbol {
    char *name;
    char *type;
    struct Symbol *next;
} Symbol;

typedef struct Scope {
    Symbol *symbols;
    struct Scope *parent;
} Scope;

void symtab_init(Scope *scope, Scope *parent);
void symtab_destroy(Scope *scope);
int symtab_insert(Scope *scope, const char *name, const char *type);
const Symbol *symtab_lookup(const Scope *scope, const char *name);

#endif
