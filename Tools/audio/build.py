"""Rebuild every sound:  <PYTHON> Tools/audio/build.py [name_substring ...]"""
import json, os, sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsp import SR, rng_for, db, ramp_in, ramp_out, n_of, hp, circ_eq
import jelly, world, ambience, music

ROOT = __import__('os').environ.get('UG_ROOT','.')
OUT = ROOT + '/Art/Export/audio/'
ALL = {}
for m in (jelly, world, ambience, music):
    ALL.update(m.SOUNDS)

# sample-peak targets (dBFS); mix balance is carried by gain_db in the manifest
PEAK = {'jelly': -2.0, 'dew': -3.0, 'prop': -2.0, 'creature': -2.5, 'world': -2.5, 'ui': -6.0, 'ambience': -7.0, 'music': -2.0}


def true_peak(x):
    X = x if x.ndim > 1 else x[:, None]
    return max(np.abs(resample_poly(X[:, c], 4, 1)).max() for c in range(X.shape[1]))


def finish(x, name, cat):
    loop = name.endswith('_loop')
    if loop:
        x = circ_eq(x, 28)
    else:
        X = x if x.ndim > 1 else x[:, None]
        X = np.stack([hp(X[:, c], 30) for c in range(X.shape[1])], 1)
        level = np.abs(X).max(1)
        last = np.nonzero(level > level.max() * db(-60))[0][-1]          # trim silence, keep natural tail
        X = X[:min(len(X), last + n_of(0.03))]
        for c in range(X.shape[1]):
            ramp_in(X[:, c], 0.0012)
            ramp_out(X[:, c], 0.03)
        x = X if x.ndim > 1 else X[:, 0]
    x = x * db(PEAK[cat]) / np.abs(x).max()
    tp = true_peak(x)
    if tp > db(-1.1):
        x = x * db(-1.1) / tp
    return x, loop


def main():
    want = sys.argv[1:]
    need = json.load(open(ROOT + '/Tools/audio/audio_list.json'))
    missing = [n for n in need if n not in ALL]
    assert not missing, missing
    os.makedirs(OUT, exist_ok=True)
    manifest = []
    for name in need:
        cat, fn, gain = ALL[name]
        manifest.append({'name': name, 'loop': name.endswith('_loop'), 'category': cat, 'gain_db': gain})
        if want and not any(w in name for w in want):
            continue
        rng = rng_for(name)
        x, _ = finish(fn(rng), name, cat)
        dither = (rng.random(x.shape) - rng.random(x.shape)) / 32768.0
        if not name.endswith('_loop'):
            dither[:48] = 0
            dither[-48:] = 0
        wavfile.write(OUT + name + '.wav', SR, np.clip(np.round((x + dither) * 32767), -32768, 32767).astype(np.int16))
    json.dump(manifest, open(OUT + 'manifest.json', 'w'), indent=1)
    print('built', len([n for n in need if not want or any(w in n for w in want)]), 'of', len(need))


if __name__ == '__main__':
    main()
