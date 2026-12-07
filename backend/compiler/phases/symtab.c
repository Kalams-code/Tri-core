#include "symtab.h"

#include <stdlib.h>
#include <string.h>

static char *copy_text(const char *text) {
    size_t length = strlen(text) + 1;
    char *copy = malloc(length);
    if (copy) memcpy(copy, text, length);
    return copy;
}

void symtab_init(Scope *scope, Scope *parent) {
    if (!scope) return;
    scope->symbols = NULL;
    scope->parent = parent;
}

void symtab_destroy(Scope *scope) {
    if (!scope) return;
    Symbol *symbol = scope->symbols;
    while (symbol) {
        Symbol *next = symbol->next;
        free(symbol->name);
        free(symbol->type);
        free(symbol);
        symbol = next;
    }
    scope->symbols = NULL;
}

int symtab_insert(Scope *scope, const char *name, const char *type) {
    if (!scope || !name || !type || symtab_lookup(scope, name)) return 0;
    Symbol *symbol = calloc(1, sizeof(*symbol));
    if (!symbol) return 0;
    symbol->name = copy_text(name);
    symbol->type = copy_text(type);
    if (!symbol->name || !symbol->type) {
        free(symbol->name);
        free(symbol->type);
        free(symbol);
        return 0;
    }
    symbol->next = scope->symbols;
    scope->symbols = symbol;
    return 1;
}

const Symbol *symtab_lookup(const Scope *scope, const char *name) {
    for (const Scope *current = scope; current; current = current->parent) {
        for (const Symbol *symbol = current->symbols; symbol; symbol = symbol->next) {
            if (strcmp(symbol->name, name) == 0) return symbol;
        }
    }
    return NULL;
}
