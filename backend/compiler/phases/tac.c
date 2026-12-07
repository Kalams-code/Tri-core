#include "tac.h"

#include <stdlib.h>

TACInstruction *tac_generate(void *ast_root) {
    (void)ast_root;
    /* TODO: port the Python IR generator's AST-to-TAC lowering. */
    return NULL;
}

void tac_destroy(TACInstruction *instructions) {
    while (instructions) {
        TACInstruction *next = instructions->next;
        free(instructions->operation);
        free(instructions->arg1);
        free(instructions->arg2);
        free(instructions->result);
        free(instructions);
        instructions = next;
    }
}
