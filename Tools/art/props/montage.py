"""Contact strips of several angles per asset: python montage.py out.png SM_A SM_B ... (run after preview.py --close --views=...)."""
import sys, glob
from PIL import Image, ImageDraw
T = (__import__('os').environ.get('UG_SCRATCH','_scratch')+'/props/tiles')
out, names = sys.argv[1], sys.argv[2:]
n = len(glob.glob(f'{T}/close_{names[0]}_v*.png'))
w, h = 1280 // n, 1280 // n * 3 // 4
c = Image.new('RGB', (1280, h * len(names)))
for r, name in enumerate(names):
    for i in range(n):
        c.paste(Image.open(f'{T}/close_{name}_v{i}.png').convert('RGB').resize((w, h), Image.LANCZOS), (i * w, r * h))
    ImageDraw.Draw(c).text((6, r * h + 4), name, fill=(255, 255, 255))
c.save(out)
