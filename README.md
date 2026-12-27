# Py to C++ Transpiler

Experimental Python-to-C++ transpiler built around Python's `ast` module. It
converts a small Python subset into C++ that runs through a lightweight value
runtime in `current/PY2.cpp`.

This is a prototype, not a complete Python implementation.

## Supported Python

- Scalar values: `int`, `float`, `char`, and `str`
- Lists, indexing, and `append`
- Arithmetic and comparisons
- `if`/`else`, functions, and recursion
- `print`

Only this subset is supported; other Python syntax is not handled reliably.

## Run

The active pipeline reads `current/PY-IN.py`, writes
`output/PY-OUT.cpp`, and prints the generated source:

```bash
python3 current/PY2-CPP.py
clang++ -std=c++17 output/PY-OUT.cpp -o output/test
./output/test
```

No third-party Python packages are required. To translate a different sample,
replace the contents of `current/PY-IN.py` and run the commands again.

## Repository Layout

```text
current/            active lexer/transpiler, C++ runtime, and sample programs
output/             generated C++ and compiled output
core-cpp/           earlier parser and runtime experiments
py-cpp-prim-ops/    standalone primitive-operation prototypes
expired/            superseded implementations kept for reference
```

`current/` is the supported path. The remaining directories are historical
experiments rather than alternate entry points.
