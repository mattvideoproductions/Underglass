# Everything in one editor session: masters, jelly materials, each helper's imports, then the world.
import unreal,glob,os,traceback
_R=os.environ.get('UG_ROOT',(__import__('os').environ.get('UG_ROOT','.')+'/'))
_what=os.environ.get('UG_ALL','materials lanes world').split()
def _run(f):
    try:
        exec(compile(open(f,encoding='utf-8').read(),f,'exec'),{'__name__':'__main__','__file__':f,'unreal':unreal});unreal.log('ALL ok '+os.path.basename(f))
    except Exception:unreal.log_error('ALL FAILED '+f+'\n'+traceback.format_exc())
if 'masters' in _what:_run(_R+'Tools/ue_masters.py')
if 'materials' in _what:_run(_R+'Tools/ue_materials.py')
if 'lanes' in _what:
    for f in sorted(glob.glob(_R+'Tools/lanes/*_import.py')):_run(f)
if 'world' in _what:_run(_R+'Tools/ue_world.py')
unreal.log('ALL DONE')
