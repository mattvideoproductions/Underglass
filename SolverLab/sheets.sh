cd ${UG_ROOT:-$PWD}/SolverLab; for n in "$@"; do ${PYTHON:-python} view.py $n 8; done; ${PYTHON:-python} - "$@" <<'P'
import sys
from PIL import Image
ims=[Image.open(f'out/{n}.png') for n in sys.argv[1:]]
W=ims[0].width;o=Image.new('RGB',(W,sum(i.height for i in ims)));y=0
for i in ims:o.paste(i,(0,y));y+=i.height
o.resize((W//2,o.height//2)).save('out/all.png')
P
