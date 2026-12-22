for f in('Tools/lanes/garden_import.py','Tools/ue_world.py'):exec(compile(open((__import__('os').environ.get('UG_ROOT','.')+'/')+f,encoding='utf-8').read(),f,'exec'),{'__name__':'__main__','__file__':f})
import unreal;unreal.log('ALL DONE')
