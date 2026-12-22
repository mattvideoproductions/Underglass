"""python sheet.py out.png cols name [name ...]  - grid of preview cells with labels."""
import sys, os
from PIL import Image, ImageDraw
out, cols, names = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
W, H = 640, 440
rows = (len(names) + cols - 1) // cols
im = Image.new('RGB', (W * cols, H * rows), (16, 14, 12))
for i, n in enumerate(names):
    c = Image.open((__import__('os').environ.get('UG_SCRATCH','_scratch')+f'/life/cell_{n}.png')).convert('RGB').resize((W, H))
    ImageDraw.Draw(c).text((8, 6), n, fill=(240, 230, 210))
    im.paste(c, ((i % cols) * W, (i // cols) * H))
if im.width > 1280:
    im = im.resize((1280, round(im.height * 1280 / im.width)), Image.LANCZOS)
im.save(out)
print('SHEET', out)
