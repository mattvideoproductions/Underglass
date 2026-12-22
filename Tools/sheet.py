import sys,glob,os
from PIL import Image,ImageDraw
d,o,cols,w=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]);f=sorted(glob.glob(d+'/*.png'));f=[x for x in f if not sys.argv[5:] or any(k in x for k in sys.argv[5:])]
h=w*9//16;S=Image.new('RGB',(w*cols,h*((len(f)+cols-1)//cols)))
for i,x in enumerate(f):
    S.paste(Image.open(x).convert('RGB').resize((w,h)),((i%cols)*w,(i//cols)*h));ImageDraw.Draw(S).text(((i%cols)*w+6,(i//cols)*h+4),os.path.basename(x),fill='yellow')
S.save(o,quality=88)
