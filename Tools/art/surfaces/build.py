"""Rebuild surfaces: python Tools/art/surfaces/build.py [name ...]   (one process per surface)"""
import os, sys, time, subprocess, importlib
HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = ['aged_wood', 'terracotta', 'moss', 'soil', 'brass', 'copper', 'stone', 'iron_paint', 'brick',
         'floor_tile', 'dark_wood', 'steel', 'paper', 'twine', 'ceramic', 'bark']


def one(name):
    sys.path.insert(0, HERE)
    import lib
    mod = importlib.import_module('recipes.' + name)
    t = time.time()
    T = lib.Tile(name, mod.TILE_M)
    meta = lib.save(T, mod.build(T), mod.RELIEF_CM)
    print(f"{name:12s} {time.time() - t:5.0f}s rough {meta['rough_p2_p98']} metal {meta['metal_mean']}", flush=True)


if __name__ == '__main__':
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == '--one':
        one(args[1])
    else:
        bad = 0
        for nm in args or NAMES:
            bad |= subprocess.call([sys.executable, os.path.abspath(__file__), '--one', nm])
        sys.exit(bad)
