# Gate for the wave 2 sound lane: builds voice_render from the game's synthesiser and measures what it really produces.
# Run: <PYTHON> Tools/check_audio_w2.py
import glob, os, re, subprocess, sys
import numpy as np
from scipy.io import wavfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')).replace('\\', '/')
OUT = (__import__('os').environ.get('UG_SCRATCH','_scratch')+'/sound/gate/')
EXE = ROOT + '/Tools/voice_render/out/voice_render.exe'
BANK = ROOT + '/Art/Export/audio/wave2_bank.bin'
SR = 48000
os.makedirs(OUT, exist_ok=True)
fails = []

LISTED = ('break_clay break_glass thud_paper thud_ceramic thud_moss thud_leaf spore boing petal web_pluck web_tear '
          'chime_1 chime_2 chime_3 chime_4 chime_5 jar_cork firefly_hum marble_roll_loop marble_click ruler_twang tin_open bell_tab '
          'rain_drop rain_glass_loop steam_hiss_loop drip butterfly_flutter hatch snail_slide fish_plop watch_tick clench puddle_in puddle_out '
          'leaf_crackle leaf_tear leaf_shatter paper_rustle bee_buzz_loop bee_warmup bee_angry bee_drink ant_drum ant_steps_loop spider_step '
          'spider_pounce spider_thrum centipede_run_loop centipede_hiss bite blob_back grow_stage_1 grow_stage_2 grow_stage_3 grow_stage_4 '
          'domino thread_creak latch pulley_loop bucket_fill wood_roll_loop pot_roll_loop').split()


def row(name, ok, text):
    print('%-4s %-22s %s' % ('PASS' if ok else 'FAIL', name, text))
    if not ok:
        fails.append(name)


def used_in_code():
    names, stuff = set(), {'clay'}
    for f in glob.glob(ROOT + '/Source/Underglass/**/*.cpp', recursive=True):
        if '/Voice' in f.replace('\\', '/') or os.path.basename(f) in ('Sound_.cpp', 'Voice_.cpp'):
            continue
        s = open(f, encoding='utf-8', errors='ignore').read()
        for m in re.finditer(r'UGSound\([^;]*?"([a-z0-9_%]+)"', s):
            names.add(m.group(1))
        stuff |= set(re.findall(r'Stuff\s*=\s*"(\w+)"', s))
    for f in glob.glob(ROOT + '/Tools/**/*.py', recursive=True):
        s = open(f, encoding='utf-8', errors='ignore').read()
        stuff |= set(re.findall(r"prop\('SM_\w+',[^)]*?'(clay|wood|metal|glass|paper|ceramic|stone|leaf|moss|cork|tin|brass)'", s))
    out = set()
    for n in names:
        if n.startswith('thud_%') or n.startswith('break_%'):
            out |= {n.split('%')[0] + x for x in stuff if n.startswith('thud') or x in ('clay', 'glass', 'ceramic', 'wood')}
        elif n == 'dew_%d':
            out |= {'dew_%d' % i for i in range(1, 7)}
        elif n == 'essence_%s':
            out |= {'essence_' + x for x in ('honey', 'frost', 'glow')}
        else:
            out.add(n)
    return out


MATS = 'wood clay ceramic glass brass tin stone paper leaf soil moss chitin cork fungus gel ice'.split()


def line(t, typ, fam, mat='wood', key=0, p=()):
    p = list(p) + [0] * (15 - len(p))
    return '%.4f %d %s %s %u ' % (t, typ, fam, mat, key) + ' '.join('%g' % v for v in p)


def hit(t, fam, mat='wood', strength=.6, size=100, wet=0, damp=0, hard=1, key=7, pitch=1, typ=0, rate=1):
    return line(t, typ, fam, mat, key, (0, 0, 0, strength, size, wet, damp, 0, pitch, rate, hard))


def render(name, lines, extra=(), floats=True):
    log, wav = OUT + name + '.log', OUT + name + '.wav'
    open(log, 'w').write('\n'.join(lines) + '\n')
    r = subprocess.run([EXE, log, wav, '--bank', BANK] + (['--float'] if floats else []) + list(extra), capture_output=True, text=True, check=True)
    x = wavfile.read(wav)[1].astype(float)
    return x, r.stdout


def mono(x):
    return x.mean(1)


def centroid(x):
    n = 1 << int(np.ceil(np.log2(len(x))))
    p = np.abs(np.fft.rfft(x, n)) ** 2
    f = np.fft.rfftfreq(n, 1 / SR)
    m = f > 30
    return float((f[m] * p[m]).sum() / (p[m].sum() + 1e-30))


def energy_db(x):
    return 10 * np.log10((x ** 2).sum() + 1e-30)


def t60(x):
    e = np.cumsum((x ** 2)[::-1])[::-1]
    d = 10 * np.log10(e / e[0] + 1e-12)
    a, b = np.argmax(d < -5), np.argmax(d < -35)
    if b <= a:
        return len(x) / SR
    return (b - a) / SR * 2


def takes(name, kw, n=10, gap=2.5, dry=True):
    """n separate strikes of one event, returned as n mono segments."""
    x, _ = render(name, [hit(i * gap, **kw) for i in range(n)], ['--dry'] if dry else [])
    m = mono(x)
    return [m[int(i * gap * SR):int((i + 1) * gap * SR)] for i in range(n)]


# ---------------------------------------------------------------- build
# (not through 'bash': from a Windows python that can be WSL's, which silently builds nothing)
VR = ROOT + '/Tools/voice_render'
os.makedirs(VR + '/out', exist_ok=True)
if os.path.exists(EXE):
    os.remove(EXE)
bat = re.search(r"<<'B'\n(.*?)\nB\n", open(VR + '/build.sh').read(), re.S).group(1)
open(VR + '/out/b.bat', 'w').write(bat + '\n')
r = subprocess.run(['cmd', '/c', 'out\\b.bat'], cwd=VR, capture_output=True, text=True)
row('renderer build', os.path.exists(EXE), 'voice_render.exe from Voice/*.cpp ' + ' '.join(l for l in r.stdout.splitlines() if ': error' in l)[:300])
if not os.path.exists(EXE):
    sys.exit(1)
have = dict((a, b == '1') for a, b in (s.split() for s in subprocess.run([EXE, '--families'], capture_output=True, text=True).stdout.splitlines()))

# ---------------------------------------------------------------- every family sounds, none borrowed
need = sorted(set(LISTED) | used_in_code())
missing = [n for n in need if n not in have]
row('families present', not missing, '%d needed, %d in the table, missing %s' % (len(need), len(have), missing or 'none'))
sig, quiet = {}, []
for n in need:
    if n not in have:
        continue
    mat = n.split('_', 1)[1] if n.startswith(('thud_', 'break_')) else 'wood'
    mat = 'brass' if mat == 'metal' else mat
    x, _ = render('fam_' + n, [hit(0, n, mat, .7, 100, key=0 if have[n] else 7)])
    m = mono(x)
    pk = np.abs(m).max()
    if pk < 10 ** (-34 / 20):
        quiet.append('%s %.0f dB' % (n, 20 * np.log10(pk + 1e-12)))
    m = np.pad(m, (0, max(0, SR * 3 - len(m))))[:SR * 3]
    F = np.abs(np.fft.rfft(m[:SR * 3 // 1024 * 1024].reshape(-1, 1024) * np.hanning(1024), axis=1))
    bands = np.log(np.add.reduceat(F, np.unique(np.geomspace(1, 512, 40).astype(int)), axis=1) + 1e-4).ravel()
    sig[n] = bands - bands.mean()
row('every family sounds', not quiet, 'quiet: %s' % (quiet or 'none'))
pairs = []
names = list(sig)
for i, a in enumerate(names):
    for b in names[i + 1:]:
        c = float(np.dot(sig[a], sig[b]) / (np.linalg.norm(sig[a]) * np.linalg.norm(sig[b]) + 1e-12))
        pairs.append((c, a, b))
pairs.sort(reverse=True)
row('none borrowed', pairs[0][0] < .985, 'closest two: %s / %s, spectrogram correlation %.3f (bar 0.985)' % (pairs[0][1], pairs[0][2], pairs[0][0]))

# ---------------------------------------------------------------- 60 s of random contacts
rng = np.random.default_rng(5)
ev, times, t = [], [], 0.0
fams = sorted(have)
while t < 60:
    f = fams[rng.integers(len(fams))]
    s = float(rng.choice([rng.uniform(0, 1.5), 40.0, -3.0, 0.0], p=[.94, .02, .02, .02]))
    p = [float(rng.uniform(-3000, 3000)) for _ in range(3)] + [s, float(rng.choice([1, rng.uniform(4, 600), 5000])),
         float(rng.uniform(-.2, 1.4)), float(rng.uniform(0, 1)), float(rng.uniform(0, 1)), float(rng.uniform(.3, 2.5)), float(rng.uniform(.1, 3)), float(rng.uniform(0, 2))]
    ev.append(line(t, 1 if have[f] else 0, f, MATS[rng.integers(len(MATS))], int(rng.integers(1, 6)), p))
    times.append(t)
    if rng.random() < .5:      # the body, thrashing
        g = [0, 0, 0, float(rng.choice([.6, 1, 2, 4, 7])), float(rng.uniform(0, 2500)), float(rng.random() < .7), float(rng.random() < .2), float(rng.random() < .2),
             float(rng.random()), float(rng.uniform(.5, 2)), float(rng.uniform(0, 40)), float(rng.uniform(0, 9000)), float(rng.random() < .1), float(rng.random() < .15), float(rng.uniform(10, 900))]
        ev.append(line(t, 2, '-', MATS[rng.integers(len(MATS))], int(rng.integers(1, 9)), g))
    if rng.random() < .1:
        ev.append(line(t, 3, '-', p=[float(rng.uniform(-2000, 2000)), 0, 0, 0, 1, 0, float(rng.random() < .3), float(rng.random() < .3)]))
    t += float(rng.exponential(.035))
x, out = render('random', ev, ['--len', '60', '--onsets', OUT + 'random.onsets'])
finite = bool(np.isfinite(x).all())
peak = 20 * np.log10(np.abs(x).max() + 1e-12)
jump = np.abs(np.diff(x, axis=0)).max(1)
# "impacts": the first 3 ms of every strike, burst or snap the model itself starts (many come well after their command)
mask = np.zeros(len(jump), bool)
for on in np.loadtxt(OUT + 'random.onsets', dtype=np.int64):
    mask[max(0, on - 8):on + 144] = True
clicks = int((jump[~mask] > .25).sum())
row('random 60 s', finite and peak <= -1.0 and clicks == 0, 'finite %s, peak %.2f dBFS, jumps>0.25 outside impacts %d (largest %.3f; impacts cover %.0f%% of the run), %d events' % (finite, peak, clicks, jump[~mask].max(), mask.mean() * 100, len(ev)))
# and with nothing struck at all (rolling, flowing, the body thrashing, loops cutting in and out): no excuse for any jump
loops = [f for f in fams if have[f]]
ev2, t = [], 0.0
while t < 60:
    f = loops[rng.integers(len(loops))]
    ev2.append(line(t, 1, f, MATS[rng.integers(len(MATS))], int(rng.integers(1, 4)), (float(rng.uniform(-900, 900)), 0, 0, float(rng.choice([0, rng.uniform(0, 2)])), float(rng.uniform(4, 600)), 0, 0, float(rng.random() < .3), 1, float(rng.uniform(.1, 3)), 1)))
    ev2.append(line(t, 2, '-', MATS[rng.integers(len(MATS))], int(rng.integers(1, 9)), (0, 0, 0, float(rng.choice([.6, 1, 2, 4, 7])), float(rng.uniform(0, 2500)), float(rng.random() < .7), float(rng.random() < .2), float(rng.random() < .2),
                  float(rng.random()), float(rng.uniform(.5, 2)), float(rng.uniform(0, 40)), float(rng.uniform(0, 9000)), float(rng.random() < .1), float(rng.random() < .15), 300)))
    t += float(rng.exponential(.05))
y, _ = render('continuous', ev2, ['--len', '60'])
j2 = np.abs(np.diff(y, axis=0)).max()
pk2 = 20 * np.log10(np.abs(y).max() + 1e-12)
row('continuous 60 s', bool(np.isfinite(y).all()) and j2 <= .25 and pk2 <= -1.0, 'largest sample jump %.3f anywhere (<= 0.25), peak %.2f dBFS' % (j2, pk2))
cost = float(re.search(r'cost_ms_per_10ms ([\d.]+)', out).group(1))
worst = float(re.search(r'worst_block_ms ([\d.]+)', out).group(1))
voices = int(re.search(r'peak_voices (\d+)', out).group(1))
row('cost', cost < .8 and voices <= 32, '%.3f ms per 10 ms of sound (bar 0.8), worst 5.3 ms block %.2f ms, peak %d voices' % (cost, worst, voices))

# ---------------------------------------------------------------- doubling the impulse
for label, kw in [(m, dict(fam='thud_' + m, mat=m)) for m in ('wood', 'clay', 'glass', 'brass', 'ceramic', 'stone')] + [('splat', dict(fam='splat', mat='wood', hard=0, size=50))]:
    a = takes('imp1_' + label, dict(kw, strength=.35), 12)
    b = takes('imp2_' + label, dict(kw, strength=.7), 12)
    dl = np.median([energy_db(v) for v in b]) - np.median([energy_db(v) for v in a])
    ca, cb = np.median([centroid(v) for v in a]), np.median([centroid(v) for v in b])
    row('impulse x2 ' + label, 4 <= dl <= 8 and cb >= ca * 1.08, 'level +%.1f dB (4..8), centroid %.0f -> %.0f Hz %+.0f%% (>= +8%%)' % (dl, ca, cb, (cb / ca - 1) * 100))

# ---------------------------------------------------------------- size
ca = np.median([centroid(v) for v in takes('splat06', dict(fam='splat', hard=0, size=30, strength=.6), 12, dry=False)])
cb = np.median([centroid(v) for v in takes('splat4', dict(fam='splat', hard=0, size=200, strength=.6), 12, dry=False)])
row('size 0.6 vs 4 splat', cb <= ca * .6, 'centroid %.0f -> %.0f Hz, %.0f%% lower (>= 40%%)' % (ca, cb, (1 - cb / ca) * 100))

# ---------------------------------------------------------------- never identical
a, b = takes('twice', dict(fam='thud_wood'), 2)
n = min(len(a), len(b))
same = float(np.abs(a[:n] - b[:n]).max())
allsame = []
for f in ('splat', 'thud_clay', 'chime_1', 'leaf_crackle', 'watch_tick', 'ui_move'):
    a, b = takes('twice_' + f, dict(fam=f), 2, 4.0)
    if np.abs(a[:n] - b[:n]).max() < 1e-4:
        allsame.append(f)
row('never identical', same > 1e-3 and not allsame, 'wood twice differs by up to %.3f; identical: %s' % (same, allsame or 'none'))

# ---------------------------------------------------------------- wet against dry wood
d = np.median([t60(v) for v in takes('dry', dict(fam='thud_wood', strength=.6))])
w = np.median([t60(v) for v in takes('wet', dict(fam='thud_wood', strength=.6, wet=1.0))])
row('wet wood decays fast', w <= d * .7, 'T60 %.3f -> %.3f s, %.0f%% shorter (>= 30%%)' % (d, w, (1 - w / d) * 100))

# ---------------------------------------------------------------- materials tell apart
M = {}
for m in ('clay', 'glass', 'brass', 'wood'):
    v = takes('mat_' + m, dict(fam='thud_' + m, mat=m), 12, 6.0)
    M[m] = (np.median([centroid(s) for s in v]), np.median([t60(s) for s in v]))
    print('     %-6s centroid %6.0f Hz   T60 %.2f s' % (m, *M[m]))
bad = []
keys = list(M)
for i, a in enumerate(keys):
    for b in keys[i + 1:]:
        dc = abs(M[a][0] - M[b][0]) / min(M[a][0], M[b][0])
        dt = abs(M[a][1] - M[b][1]) / min(M[a][1], M[b][1])
        if max(dc, dt) < .2:
            bad.append('%s/%s' % (a, b))
row('materials differ', not bad, 'pairs closer than 20%% in both: %s' % (bad or 'none'))

# ---------------------------------------------------------------- the game itself (after: bash Tools/shots.sh sound_gate)
blog, glog = ROOT + '/Saved/UG/build.log', ROOT + '/Saved/UG/sound_gate/game.log'
if not os.path.exists(glog):
    glog = ROOT + '/Saved/UG/game.log'
if os.path.exists(blog):
    raw = open(blog, 'rb').read()
    row('game build', 'Result: Succeeded' in raw.decode('utf-16' if raw[:2] == b'\xff\xfe' else 'utf-8', 'ignore'), blog)
else:
    print('     game build             not run yet')
s = open(glog, errors='ignore').read() if os.path.exists(glog) else ''
if 'sound_gate' in s:
    miss = sorted(set(re.findall(r'sound: missing family (\S+)', s)))
    row('bot run', not miss and 'bot: RESULT PASS' in s, 'missing-sound warnings %d %s, bot %s' % (len(miss), miss, 'PASS' if 'bot: RESULT PASS' in s else 'not passed'))
else:
    print('     bot run                not run yet (bash Tools/shots.sh sound_gate)')
print('RESULT', 'FAIL %d %s' % (len(fails), fails) if fails else 'PASS')
sys.exit(1 if fails else 0)
