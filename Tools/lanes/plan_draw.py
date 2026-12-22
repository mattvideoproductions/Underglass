import json,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as p,collections
D=json.load(open((__import__('os').environ.get('UG_ROOT','.')+'/Saved/UG/plan.json')));f,ax=p.subplots(1,2,figsize=(22,10));cm=p.get_cmap('tab20');F=sorted({d[1] for d in D})
for k,(lo,hi) in enumerate(((-6,40),(-30,-6))):
    for n,g,(x,y,z,a,b,c) in D:
        if a>40 or b>40 or a<.6 or 'Light' in g:continue
        if not(lo<=z-c<hi) :continue
        ax[k].add_patch(p.Rectangle((x-a,y-b),2*a,2*b,fill=False,ec=cm(F.index(g)%20),lw=.8))
        if a*b>4:ax[k].text(x,y,n[:16]+' %.0f'%(z+c),fontsize=5,ha='center')
    ax[k].set_xlim(-95,95);ax[k].set_ylim(-60,60);ax[k].set_title('base z %d..%d'%(lo,hi));ax[k].grid(alpha=.3);ax[k].set_aspect('equal')
p.tight_layout();p.savefig((__import__('os').environ.get('UG_ROOT','.')+'/Saved/UG/plan.png'),dpi=100)
big=[d for d in D if max(d[2][3],d[2][4])>25];print(*['%s %s'%(d[0],d[2]) for d in big][:25],sep='\n')
