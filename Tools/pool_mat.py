# only M_Pool, from the same text as ue_materials.py
S=open((__import__('os').environ.get('UG_ROOT','.')+"/Tools/ue_materials.py"),encoding="utf-8").read();i=S.index("def goo(");e=S.index("\n",S.index("    def pi(m,i,d=0.0)"))+1;a=S.index("    # a pool: depth");b=S.index("    # spider silk: thin")
exec(compile(S[:S.index("def jelly():")]+"exec(open(R+\"Tools/ue_matlib.py\").read())\n"+S[i:e]+S[a:b]+"goo();unreal.log('POOL DONE')\n","pool","exec"),{"__name__":"__main__","unreal":__import__("unreal")})
