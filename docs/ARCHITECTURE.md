# Tri-Core Compiler Architecture

## Compilation Pipeline

```text
Source Code (C / C++ / Java)
   │
   ▼
[1. Lexer] ──────────► Token Stream (Type, Lexeme, Line, Col)
   │
   ▼
[2. Parser] ─────────► Unified Abstract Syntax Tree (AST)
   │
   ▼
[3. Semantic] ───────► Scoped Symbol Table + Type-Checked AST
   │
   ▼
[4. IR Generator] ───► Three-Address Code (TAC)
   │
   ▼
[5. Optimizer] ──────► Optimized TAC (Folding, Propagation, Algebraic, DCE)
   │
   ▼
[6. Codegen + VM] ───► Stack VM Assembly ──► Program Output
```

## Supported Language Subsets

- **C**: `#include`, `int`/`float`/`double`/`char`/`void`/`bool`, arrays, `printf`, `scanf`, `if`/`else`, `while`, `for`, `break`, `continue`, functions & recursion.
- **C++**: `#include <iostream>`, `using namespace std;`, `cout << ... << endl`, `cin >> ...`, `bool`, `string`, functions, loops, arrays.
- **Java**: `public class Main { public static void main(String[] args) { ... } }`, `static` helper methods, `System.out.println` / `System.out.print`, `int[]` / `new int[N]` / `{...}` arrays, `boolean`, `String`, loops, conditionals.

## Optimization Passes

- **Constant Folding**: Evaluates constant expressions at compile time (e.g., `(2 + 3) * 4` -> `20`).
- **Constant Propagation**: Substitutes known constant values within basic blocks.
- **Algebraic Simplification**: Eliminates identity operations (`x + 0 -> x`, `x * 1 -> x`, `x * 0 -> 0`).
- **Dead Code Elimination (DCE)**: Removes unreachable instructions after `goto`/`return` and unused temporary assignments.
