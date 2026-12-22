#!/bin/bash
# Builds and runs the soft-body tests. Always rebuilds, so the result matches the source.
cd "$(dirname "$0")/../SolverLab" && mkdir -p out && rm -f out/lab.exe
cat > out/b.bat <<'B'
@call "%VCVARS%"
cl /nologo /O2 /fp:fast /arch:AVX2 /std:c++20 /EHsc /Fo:out\ /Fe:out\lab.exe lab.cpp ..\Source\Underglass\Gel\GelSolver.cpp
B
cmd //c 'out\b.bat' && ./out/lab.exe
