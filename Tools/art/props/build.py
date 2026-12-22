"""Build the props lane.
"<BLENDER>" -b --factory-startup -t 8 -P Tools/art/props/build.py -- [all | SM_Name ...]
"""
import bpy, sys, os, json, time, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib
import arch, stands, pots, props, small  # noqa: F401  (registers assets)
import polish

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['all']
names = list(lib.ASSETS) if args in ([], ['all']) else args
man_path = os.path.join(lib.EXPORT, 'manifest.json')
os.makedirs(lib.EXPORT, exist_ok=True)
man = {}
if os.path.exists(man_path):
    man = {e['name']: e for e in json.load(open(man_path))}
failed = []
for name in names:
    t0 = time.time()
    fn, collision, custom, opts = lib.ASSETS[name]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    lib.Ctx.start(name)
    try:
        parts, hulls, notes = fn()
        e = lib.export_asset(name, parts, hulls, collision, custom, notes, opts)
        man[name] = e
        print(f"BUILT {name:24s} tris {e['tris']:7d} ucx {e['ucx']:3d} size {e['size_m']} {time.time() - t0:.1f}s", flush=True)
    except Exception:
        traceback.print_exc()
        failed.append(name)
    out = [man[n] for n in lib.ASSETS if n in man]
    json.dump(out, open(man_path, 'w'), indent=1)
print('BUILD DONE', len(names), 'failed', failed, 'manifest', len(man))
