#!/bin/bash
# Builds and runs the liquid tests; pictures to SolverLab/out/goo.jpg
cd "$(dirname "$0")/../SolverLab" && mkdir -p out && rm -f out/goolab.exe
cat > out/g.bat <<'B'
@call "%VCVARS%"
cl /nologo /O2 /fp:fast /arch:AVX2 /openmp /std:c++20 /EHsc /Fo:out\ /Fe:out\goolab.exe goolab.cpp ..\Source\Underglass\Gel\GooFluid.cpp ..\Source\Underglass\Gel\GelSolver.cpp
B
cmd //c 'out\g.bat' | grep -iE "error|warning C4[^2]" ; OMP_NUM_THREADS=8 ./out/goolab.exe
${PYTHON:-python} - <<'P'
from PIL import Image
n=['a1','a2','a3','a4','a5','w1','w2','w3','s1','s2','s3','c1','c2'];W=Image.new('RGB',(4*480,4*300))
for i,k in enumerate(n):W.paste(Image.open('out/goo_%s.ppm'%k).resize((480,300)),(i%4*480,i//4*300))
W.save('out/goo.jpg',quality=90)
P
