"""blender -b --factory-startup -t 8 -P Tools/art/life/build.py -- group [group ...]"""
import bpy, sys, os, time, importlib
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import core
GROUPS = {'wax': 'comb', 'soil': 'grounds', 'garden': 'grounds',
          'dandelion': 'plants', 'mint': 'plants', 'strawberry': 'plants', 'sundew': 'plants', 'puffball': 'plants',
          'ant': 'insects', 'ladybird': 'insects', 'spider': 'insects', 'moth': 'moth', 'worm': 'moth',
          'web': 'things', 'feather': 'things', 'watch': 'things', 'oddments': 'things'}
want = sys.argv[sys.argv.index('--') + 1:]
os.makedirs(core.EXPORT, exist_ok=True); os.makedirs(core.SCRATCH, exist_ok=True)
for g in want:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts = getattr(importlib.import_module(GROUPS[g]), 'g_' + g)()
    core.build_group(g, parts)
    print(f'GROUP {g} built in {time.time() - t0:.0f}s', flush=True)
