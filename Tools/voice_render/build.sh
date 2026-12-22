#!/bin/bash
# Builds voice_render.exe from the game's own synthesiser sources.
cd "$(dirname "$0")" && mkdir -p out
cat > out/b.bat <<'B'
@call "%VCVARS%" >nul
cl /nologo /O2 /fp:fast /arch:AVX2 /std:c++20 /EHsc /W3 /Fo:out\ /Fe:out\voice_render.exe main.cpp ..\..\Source\Underglass\Voice\Vox.cpp ..\..\Source\Underglass\Voice\Recipes.cpp
B
cmd //c 'out\b.bat'
