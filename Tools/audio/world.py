"""Struck props, water, valve, leaves, cork, bloom, creatures, UI."""
import numpy as np
from dsp import *

# ---------------------------------------------------------------- struck objects
BAR = [1, 2.756, 5.404, 8.933, 13.34, 18.64, 24.82]           # free-free beam
PLATE = [1, 2.5, 4, 5, 6.5, 8.5, 9, 10, 12.5, 13, 14.5, 16, 17, 18.5, 20]
SHELL = [1, 2.32, 4.25, 6.63, 9.38, 12.5, 16.0, 19.9]         # thin open shell (pot, jar)


def modes(rng, mat, v):
    if mat == 'clay':
        f0 = [455, 610][v]
        r = np.array([x * d for x in SHELL for d in (1, 1.043)] + [1.62, 3.1, 5.3])
        f = f0 * r * rng.uniform(0.98, 1.02, len(r))
        d = 26 + 4.5e-6 * f ** 2
        a = rng.uniform(0.3, 1, len(f)) / r ** 0.35
        return f, a, d, 0.55
    if mat == 'wood':
        f0 = [176, 232][v]
        r = np.array(BAR[:6] + [1.47, 3.14, 4.05, 6.6, 7.7, 10.4, 11.9, 15.1, 2.09])
        f = f0 * r * rng.uniform(0.97, 1.03, len(r))
        d = 28 + 3.5e-5 * f ** 2                              # damping rises with f^2: no ringing
        a = rng.uniform(0.4, 1, len(f)) / r ** 0.6
        return f, a, d, 0.45
    if mat == 'glass':
        f0 = [640, 880][v]
        r = np.array(PLATE if v == 0 else [x * d for x in SHELL[:7] for d in (1, 1.006)])
        f = f0 * r * rng.uniform(0.995, 1.005, len(r))
        d = 4.2 + 1.3e-7 * f ** 2
        a = rng.uniform(0.3, 1, len(f)) / r ** 0.2
        return f, a, d, 1.5
    f0 = [296, 523][v]                                        # v0 pipe, v1 steel tool
    base = BAR[:6] + ([2.11, 3.93, 6.28, 7.02] if v == 0 else [3.11, 6.22, 4.2, 7.55])
    r = np.array([x * d for x in base for d in (1, 1.004)])
    f = f0 * r * rng.uniform(0.998, 1.002, len(r))
    d = 2.6 + 7e-8 * f ** 2
    a = rng.uniform(0.3, 1, len(f)) / r ** 0.2
    return f, a, d, 2.2


def thud(rng, mat, v):
    f, a, d, dur = modes(rng, mat, v)
    contact = {'clay': 1.0, 'wood': 1.7, 'glass': 0.55, 'metal': 0.5}[mat] * [1.0, 0.85][v]
    x = np.zeros(n_of(dur + 0.2))
    add(x, modal(f, a, d, dur, rng, contact, 0.12, (300, 3500)), 0.0, 0.75)
    weight = {'clay': 0.45, 'wood': 0.6, 'glass': 0.25, 'metal': 0.3}[mat]
    add(x, thump([150, 172][v], [98, 115][v], 0.055, 0.005), 0.0, weight)
    add(x, slap(rng, 400, 1700, 0.006, 0.016 + 0.004 * v), 0.001, 0.2)         # soft jelly meets it
    cloud(x, rng, 7, 0.004, 0.09 + 0.03 * v, (1.0, 2.8), 0.035)
    ramp_out(x, dur * 0.2)
    ramp_in(x, 0.0025)                                        # jelly is the striker: rounded onset
    return room(x, 'glass', -22, 0.5)


# ---------------------------------------------------------------- water
def stream(rng, n, rate, r_mm, gain, circular=True):
    """Poisson bubbles of a running stream."""
    x = np.zeros(n)
    t = 0.0
    lo, hi = r_mm
    while t < n / SR:
        r = lo * (hi / lo) ** (rng.random() ** 1.3)
        (cadd if circular else add)(x, bubble(radius_f(r), rng.uniform(0.05, 0.2), 0.0012, 0.75), t,
                                    gain * (r / hi) ** 0.6 * rng.uniform(0.2, 1))
        t += rng.exponential(1.0 / rate)
    return x


def water_run_loop(rng):
    n = n_of(10.0)
    x = stream(rng, n, 420, (0.6, 6.0), 0.12)
    x += periodic_noise(rng, n, band_shape(250, 2600, 1, -0.4)) * 0.035 * (1 + 0.35 * slow_noise(rng, n, 5))
    x += periodic_noise(rng, n, band_shape(80, 240, 3)) * 0.05 * (1 + 0.5 * slow_noise(rng, n, 3))
    for _ in range(26):
        cadd(x, bubble(rng.uniform(260, 620), 0.2, 0.004, 0.8), rng.uniform(0, 10), rng.uniform(0.05, 0.13))
    return croom(circ_eq(x, 50, 9000), 'bench', -20)


def valve_turn_loop(rng):
    L = 9.0
    n = n_of(L)
    drive = np.zeros(n)
    speed = lambda t: 1 + 0.35 * np.sin(TAU * t * 6 / L) + 0.15 * np.sin(TAU * t * 14 / L + 1)
    t = 0.0
    while t < L:                                           # stick-slip on a corroded thread
        drive[n_of(t) % n] += rng.uniform(0.4, 1.0) * (0.35 + speed(t) * 0.65)
        t += rng.uniform(0.75, 1.3) / (68 * speed(t))
    k = n_of(0.0016)
    d = np.zeros(n)
    d[:k] = np.sin(np.linspace(0, np.pi, k))
    drive = np.fft.irfft(np.fft.rfft(drive) * np.fft.rfft(d), n)
    h = np.zeros(n_of(1.2))
    th = np.arange(len(h)) / SR
    for f0 in (212, 347, 508, 589, 903, 1190, 1455, 1730, 2410, 2980, 3620, 4300):
        h += np.sin(TAU * f0 * rng.uniform(0.99, 1.01) * th) * np.exp(-th * (9 + 9e-6 * f0 ** 2)) * rng.uniform(0.3, 1) * (400 / (400 + f0))
    hh = np.zeros(n)
    cadd(hh, h, 0)
    x = np.fft.irfft(np.fft.rfft(drive) * np.fft.rfft(hh), n)
    x /= np.abs(x).max()
    x *= np.clip(0.65 + 0.5 * slow_noise(rng, n, 2.5), 0.2, 1.2)
    x += periodic_noise(rng, n, band_shape(90, 300, 3)) * 0.05
    for i in range(12):                                    # thread knocks
        cadd(x, thump(160, 105, 0.05, 0.004), i * L / 12 + rng.uniform(-0.06, 0.06), 0.28)
    return croom(circ_eq(x, 60, 8000), 'bench', -19)


def gush(rng, x, at, dur, rate, gain):
    m = n_of(dur)
    y = stream(rng, m, rate, (0.7, 6.5), 0.13, False)
    u = np.linspace(0, 1, m)
    y += bp(noise(rng, m), 200, 3000) * 0.07 * (1 + 0.4 * slow_noise(rng, m, 9))
    y += bp(noise(rng, m), 75, 230) * 0.16
    y *= np.minimum(u / 0.12, 1) ** 2 * np.clip((1 - u) / 0.6, 0, 1) ** 1.4
    add(x, y, at, gain)


def valve_open(rng):
    x = np.zeros(n_of(2.6))
    f, a, d, dur = modes(rng, 'metal', 0)
    add(x, modal(f * 0.62, a, d * 2.2, 1.3, rng, 3.5, 0.2, (200, 2500)), 0.0, 0.6)
    add(x, thump(130, 72, 0.14, 0.006), 0.0, 0.7)
    add(x, modal(f * 0.9, a, d * 4, 0.5, rng, 2.0, 0.15), 0.21, 0.28)
    gush(rng, x, 0.3, 2.2, 520, 1.0)
    return room(x, 'glass', -20, 0.6)


def fountain_burst(rng):
    x = np.zeros(n_of(3.0))
    n = n_of(0.7)
    f = np.geomspace(110, 900, n)
    s = sweep_bp(noise(rng, n), f * (1 + 0.2 * slow_noise(rng, n, 16)), 3.5) * np.linspace(0, 1, n) ** 2.2
    add(x, ramp_out(s / np.abs(s).max(), 0.01), 0.0, 0.34)          # pressure building in the pipe
    add(x, thump(170, 66, 0.25, 0.008), 0.68, 0.85)
    add(x, slap(rng, 300, 3200, 0.008, 0.12), 0.68, 0.45)
    gush(rng, x, 0.66, 2.3, 800, 1.15)
    cloud(x, rng, 70, 0.68, 0.5, (1.2, 7.0), 0.12)
    for _ in range(150):                                            # spray raining back
        at = 1.2 + rng.random() ** 0.9 * 1.7
        add(x, bubble(rng.uniform(900, 5200), 0.15, 0.0008, 0.5), at, 0.075 * rng.uniform(0.2, 1) * (3.1 - at) / 2)
    return room(x, 'glass', -18, 0.9)


# ---------------------------------------------------------------- plants, cork, bloom
def leaf_grain(rng, f):
    m = n_of(0.02)
    y = sweep_bp(noise(rng, m), np.full(m, f), 2.5) * env_ad(m, 0.001, rng.uniform(0.0016, 0.005))
    return y / (np.abs(y).max() + 1e-9)


def leaf_brush(rng, v):
    dur = [0.55, 0.72, 0.45][v]
    x = np.zeros(n_of(dur + 0.3))
    n = n_of(dur)
    u = np.linspace(0, 1, n)
    swish = bp(noise(rng, n), 500 + 200 * v, 4200) * np.sin(np.pi * u ** 0.7) ** 2 * (1 + 0.8 * slow_noise(rng, n, 24))
    add(x, swish / np.abs(swish).max(), 0.0, 0.3)
    for _ in range([85, 120, 70][v]):
        at = rng.beta(2, 2.6) * dur
        add(x, leaf_grain(rng, np.exp(rng.uniform(np.log(900), np.log(6500)))), at, 0.3 * rng.random() ** 2)
    add(x, thump(165 + 20 * v, 118, 0.07, 0.025), 0.05 + 0.03 * v, 0.22)          # stem bending
    add(x, modal([238 + 60 * v, 655 + 130 * v, 1280], [1, .5, .2], [38, 60, 90], 0.25, rng, 6.0, 0), dur * 0.42, 0.2)
    return room(x, 'glass', -23, 0.35)


def cork_pop(rng):
    x = np.zeros(n_of(0.8))
    n = n_of(0.5)
    t = np.arange(n) / SR
    f = 410 + 420 * np.exp(-t / 0.012)                     # neck resonance settling as the cork clears
    y = np.sin(TAU * np.cumsum(f) / SR) * env_ad(n, 0.0015, 0.045)
    y += 0.35 * np.sin(TAU * np.cumsum(f * 2.95) / SR) * env_ad(n, 0.0015, 0.018)
    add(x, ramp_out(y, 0.1), 0.012, 0.8)
    add(x, modal([1350, 2210, 3400], [1, .6, .3], [190, 260, 380], 0.09, rng, 1.0, 0.2), 0.0, 0.2)
    add(x, slap(rng, 600, 3000, 0.0015, 0.008, 0.2), 0.012, 0.45)
    add(x, thump(175, 108, 0.06, 0.003), 0.012, 0.5)
    return room(x, 'glass', -17, 0.6)


def bloom(rng):
    x = np.zeros(n_of(4.6))
    notes = [293.66, 440.0, 587.33, 739.99, 830.61, 880.0, 1174.66, 1318.5]
    for i, f in enumerate(notes):
        at = 0.08 + 0.24 * i + rng.uniform(-0.02, 0.02)
        m = len(x) - n_of(at)
        t = np.arange(m) / SR
        y = np.sin(TAU * f * t) + 0.7 * np.sin(TAU * f * 1.0027 * t + 1) + 0.1 * np.sin(TAU * 2.32 * f * t)
        add(x, ramp_out(y * env_ad(m, 0.5, 1.15), 1.0), at, 0.085)
        add(x, bubble(f * 2, 0.04, 0.003, 0.1), at + 0.03, 0.09)
    for _ in range(300):                                   # petals and leaves unfolding
        at = rng.beta(1.7, 2.3) * 3.4
        add(x, leaf_grain(rng, np.exp(rng.uniform(np.log(700), np.log(5000)))), at, 0.09 * rng.random() ** 2)
    add(x, squelch(rng, 2.2, 260, 900, 6.0, 1.0, 7), 0.0, 0.12)
    add(x, thump(90, 147, 0.7, 0.45), 0.0, 0.28)
    ramp_out(x, 1.2)
    return room(x, 'glass', -16, 0.8)


# ---------------------------------------------------------------- creatures
def tick(rng, f=2400, body=700, hard=1.0):
    """One chitin leg or plate touching: tiny stiff modes over a hollow body resonance."""
    f = f * rng.uniform(0.82, 1.2)
    freqs = [body * rng.uniform(0.9, 1.1), body * 1.83, f, f * 1.51, f * 2.27, f * 3.05]
    amps = [0.7, 0.35, 1.0 * hard, 0.55 * hard, 0.3 * hard, 0.15 * hard]
    dec = [170, 260, 330, 430, 540, 700]
    return modal(freqs, amps, dec, 0.045, rng, 0.35, 0.18, (1200, 7000))


def creak(rng, dur, f_res, rate_a, rate_b):
    """Stick-slip creak of armour plates."""
    n = n_of(dur)
    drive = np.zeros(n)
    t = 0.0
    while t < dur:
        u = t / dur
        drive[min(n - 1, n_of(t))] = rng.uniform(0.4, 1)
        t += rng.uniform(0.8, 1.2) / (rate_a * (rate_b / rate_a) ** u)
    m = n_of(0.09)
    th = np.arange(m) / SR
    h = sum(np.sin(TAU * f_res * r * th) * np.exp(-th * d) * a
            for r, d, a in [(1, 60, 1), (1.9, 90, .6), (3.3, 140, .4), (5.1, 220, .2)])
    y = np.convolve(drive, ramp_in(h, 0.001))[:n]
    y *= np.sin(np.pi * np.linspace(0, 1, n)) ** 0.8
    return y / (np.abs(y).max() + 1e-9)


def hiss(rng, dur, lo=2200, hi=7500, flutter=55):
    n = n_of(dur)
    y = bp(noise(rng, n), lo, hi) * np.clip(0.6 + 0.6 * slow_noise(rng, n, flutter), 0, None)
    y *= np.sin(np.pi * np.linspace(0, 1, n) ** 0.6) ** 1.5
    return y / (np.abs(y).max() + 1e-9)


def woodlouse_curl(rng):
    x = np.zeros(n_of(0.8))
    t = 0.01
    for i in range(16):                                    # plates sliding over each other, closing
        add(x, tick(rng, 2000 + 90 * i, 560 + 12 * i), t, 0.18 + 0.02 * i)
        t += 0.045 * 0.89 ** i + 0.006 + rng.uniform(-0.003, 0.003)
    add(x, creak(rng, 0.32, 640, 90, 230), 0.02, 0.18)
    add(x, modal([205, 372, 640, 1010, 1530], [1, .7, .5, .3, .2], [45, 60, 85, 120, 170], 0.25, rng, 2.2, 0.1),
        t + 0.008, 0.75)                                   # the ball shuts
    return room(x, 'bench', -19)


def woodlouse_roll_loop(rng):
    L = 8.0
    n = n_of(L)
    x = np.zeros(n)
    rot = 0.5 * (1 + np.sin(TAU * np.arange(n) / SR * 3.0))          # 24 turns per loop
    x += periodic_noise(rng, n, band_shape(120, 320, 4)) * 0.075 * (0.4 + rot)
    x += periodic_noise(rng, n, band_shape(380, 620, 5)) * 0.028 * (0.5 + 0.8 * rot[::-1])
    for i in range(24):
        for j in range(7):                                 # seven plates strike the floor each turn
            at = (i + j / 7.3) / 3.0 + rng.normal(0, 0.005)
            cadd(x, tick(rng, 1900 + 110 * j, 430 + 25 * j, 0.75), at, 0.2 * rng.uniform(0.45, 1))
        cadd(x, modal([186, 344, 590], [1, .6, .3], [50, 70, 100], 0.16, rng, 3.0, 0), i / 3.0, 0.17)
    return croom(circ_eq(x, 60, 9000), 'bench', -18)


def woodlouse_flip(rng):
    x = np.zeros(n_of(1.35))
    add(x, tick(rng, 1700, 420), 0.01, 0.5)
    add(x, thump(190, 110, 0.07, 0.004), 0.2, 0.55)                  # lands on its back
    add(x, modal([228, 405, 700, 1150, 1720], [1, .7, .5, .3, .2], [35, 55, 80, 120, 170], 0.3, rng, 2.0, 0.2), 0.2, 0.6)
    t = 0.34
    while t < 1.18:                                        # fourteen legs paddling the air
        add(x, tick(rng, 3100, 900), t, 0.22 * rng.uniform(0.3, 1) * (1.3 - t))
        t += rng.exponential(0.022) + 0.006
    add(x, creak(rng, 0.45, 560, 60, 140), 0.45, 0.18)
    return room(x, 'bench', -19)


def heavy_step(rng, x, at, g, circular=False):
    put = cadd if circular else add
    put(x, thump(rng.uniform(125, 150), 68, 0.085, 0.007), at, 0.55 * g)
    put(x, modal([118, 196, 330, 545, 870, 1340], [1, .8, .55, .35, .2, .12], [38, 52, 70, 100, 150, 220], 0.22, rng, 2.6, 0.12), at, 0.4 * g)
    for i in range(3):
        put(x, tick(rng, 1500, 480), at + 0.004 + i * rng.uniform(0.009, 0.017), 0.3 * g * rng.uniform(0.5, 1))


def beetle_walk_loop(rng):
    L = 9.6
    n = n_of(L)
    x = np.zeros(n)
    for i in range(24):                                    # alternating tripods
        at = i * 0.4
        for leg in range(3):
            heavy_step(rng, x, at + leg * rng.uniform(0.014, 0.03), [1.0, 0.55, 0.4][leg] * (1 if i % 2 else 0.85), True)
        if i % 2 == 0:
            cadd(x, creak(rng, rng.uniform(0.35, 0.55), rng.uniform(230, 330), 45, 80), at + 0.11, 0.2)
        if i % 6 == 3:
            cadd(x, hiss(rng, 0.4), at + 0.08, 0.05)
    x += periodic_noise(rng, n, band_shape(75, 210, 3)) * 0.022
    return croom(circ_eq(x, 45, 9000), 'bench', -18)


def beetle_charge(rng):
    x = np.zeros(n_of(1.9))
    add(x, hiss(rng, 0.75, 2000, 8000, 80), 0.0, 0.3)               # wing cases lift
    add(x, creak(rng, 0.6, 250, 35, 110), 0.02, 0.45)
    t, gap = 0.45, 0.2
    while t < 1.75:
        heavy_step(rng, x, t, 0.6 + 0.3 * (t / 1.75))
        t += gap + rng.uniform(-0.008, 0.008)
        gap = max(0.075, gap * 0.86)
    n = n_of(1.3)
    u = np.linspace(0, 1, n)
    buzz = bp(noise(rng, n), 90, 420) * (0.55 + 0.45 * np.sin(TAU * np.cumsum(38 + 26 * u) / SR)) * u ** 1.4
    add(x, ramp_out(buzz / np.abs(buzz).max(), 0.1), 0.5, 0.45)
    return room(x, 'bench', -18)


def beetle_crash(rng):
    x = np.zeros(n_of(1.8))
    add(x, thump(140, 52, 0.22, 0.004), 0.0, 0.95)
    add(x, modal([96, 162, 251, 384, 562, 790, 1090, 1480, 2010, 2700], [1, .9, .8, .65, .5, .4, .3, .22, .15, .1],
                 [14, 19, 26, 34, 46, 60, 80, 105, 140, 190], 0.9, rng, 2.2, 0.35, (200, 4500)), 0.0, 0.8)
    for i in range(14):
        add(x, tick(rng, 1400, 420), rng.exponential(0.06), 0.45 * rng.uniform(0.3, 1))
    for i in range(34):                                    # grit and shards settling
        at = 0.1 + rng.random() ** 1.7 * 1.2
        f = rng.uniform(700, 3800)
        add(x, modal([f, f * 1.73, f * 2.6], [1, .5, .25], [110, 160, 240], 0.06, rng, 0.6, 0.2), at, 0.17 * np.exp(-at / 0.6) * rng.uniform(0.4, 1))
    add(x, creak(rng, 0.7, 190, 70, 24), 0.18, 0.28)
    return room(x, 'glass', -20, 0.6)


def beetle_defeat(rng):
    x = np.zeros(n_of(3.0))
    add(x, creak(rng, 1.3, 260, 80, 16), 0.0, 0.5)
    add(x, creak(rng, 0.9, 165, 50, 12), 0.45, 0.4)
    add(x, hiss(rng, 1.7, 1500, 6500, 30), 0.35, 0.22)               # long sagging exhale
    heavy_step(rng, x, 1.25, 1.25)
    add(x, thump(110, 48, 0.3, 0.01), 1.28, 0.8)
    t = 1.55
    gap = 0.07
    while t < 2.75:                                        # last twitches, slowing
        add(x, tick(rng, 2600, 800), t, 0.25 * (2.9 - t) / 1.4)
        t += gap * rng.uniform(0.8, 1.3)
        gap *= 1.17
    return room(x, 'glass', -21, 0.5)


# ---------------------------------------------------------------- UI (stereo, soft)
def ui(rng, kind):
    n = n_of({'move': 0.22, 'select': 0.6, 'back': 0.45}[kind])
    out = np.zeros((n, 2))
    seq = {'move': [(880.0, 0.0, 0.55)], 'select': [(587.33, 0.0, 0.6), (880.0, 0.075, 0.5), (1479.98, 0.15, 0.2)],
           'back': [(739.99, 0.0, 0.5), (493.88, 0.085, 0.55)]}[kind]
    for i, (f, at, g) in enumerate(seq):
        y = np.zeros(n)
        add(y, modal([f, f * 2.0, f * 6.27], [1, .12, .05], [16 if kind != 'move' else 34, 40, 120], n / SR - at, rng, 3.0, 0.03), at, g)
        add(y, bubble(f * 0.5, 0.18, 0.003, 0.7), at, g * 0.3)            # a little jelly in every click
        pan = 0.5 + (i - 1) * 0.12
        out[:, 0] += y * np.cos(pan * np.pi / 2)
        out[:, 1] += y * np.sin(pan * np.pi / 2)
    h = ir('bench')
    for c in range(2):
        out[:, c] += db(-20) * signal_conv(out[:, c], h[:, c])[:n]
        ramp_out(out[:, c], n / SR * 0.3)
    return out


def signal_conv(a, b):
    from scipy.signal import fftconvolve
    return fftconvolve(a, b)


SOUNDS = {}
for mat in ('clay', 'wood', 'glass', 'metal'):
    for v in range(2):
        SOUNDS['thud_%s_%d' % (mat, v + 1)] = ('prop', lambda r, m=mat, v=v: thud(r, m, v), -7)
for v in range(3):
    SOUNDS['leaf_brush_%d' % (v + 1)] = ('world', lambda r, v=v: leaf_brush(r, v), -12)
for nm, cat, fn, g in [('valve_turn_loop', 'world', valve_turn_loop, -10), ('valve_open', 'world', valve_open, -4),
                       ('water_run_loop', 'world', water_run_loop, -14), ('fountain_burst', 'world', fountain_burst, -3),
                       ('bloom', 'world', bloom, -5), ('cork_pop', 'prop', cork_pop, -6),
                       ('woodlouse_curl', 'creature', woodlouse_curl, -9), ('woodlouse_roll_loop', 'creature', woodlouse_roll_loop, -12),
                       ('woodlouse_flip', 'creature', woodlouse_flip, -9), ('beetle_walk_loop', 'creature', beetle_walk_loop, -9),
                       ('beetle_charge', 'creature', beetle_charge, -5), ('beetle_crash', 'creature', beetle_crash, -2),
                       ('beetle_defeat', 'creature', beetle_defeat, -5)]:
    SOUNDS[nm] = (cat, fn, g)
for k in ('move', 'select', 'back'):
    SOUNDS['ui_' + k] = ('ui', lambda r, k=k: ui(r, k), -14 if k == 'move' else -11)
