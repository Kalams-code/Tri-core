#ifndef TAC_H
#define TAC_H

typedef struct TACInstruction {
    char *operation;
    char *arg1;
    char *arg2;
    char *result;
    struct TACInstruction *next;
} TACInstruction;

TACInstruction *tac_generate(void *ast_root);
void tac_destroy(TACInstruction *instructions);

#endif
