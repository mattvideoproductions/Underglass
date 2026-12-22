"""Rebuilds the whole debris lane, one heavy process at a time.
python Tools/art/debris/build.py [--previews]
Needs the props and moonflower exports to exist (Art/Export/props, Art/Textures/flora_moonflower_*)."""
import subprocess, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = __import__('os').environ.get('BLENDER','blender')

def blender(script, *args):
    r = subprocess.run([BLENDER, '-b', '--factory-startup', '--python-exit-code', '1', '-P', f'{HERE}/{script}', '--', *args])
    if r.returncode: sys.exit(f'{script} failed')

subprocess.run([sys.executable, '-B', f'{HERE}/petal_tex.py'], check=True)
blender('fracture.py')
blender('loose.py')
blender('flower.py')
if '--previews' in sys.argv:
    blender('preview.py', *[f'frac:{k}' for k in ('PotMedium', 'PotSmall', 'Cloche', 'Pane', 'Jar', 'Teacup')], 'flower', 'loose1', 'loose2')
