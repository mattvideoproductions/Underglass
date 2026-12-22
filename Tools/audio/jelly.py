"""Jelly body, dew and essence sounds: bubbles + film + soft body."""
import numpy as np
from dsp import *


def splat(rng, v, hard):
    k = v  # 0..3
    dur = 1.25 if hard else 0.8
    x = np.zeros(n_of(dur))
    if hard:
        f_lo = [78, 72, 86, 68][k]
        add(x, thump(f_lo * 2.1, f_lo, [0.12, 0.14, 0.11, 0.135][k]), 0.0, 0.95)
        add(x, thump(230, 150, 0.07), 0.004, 0.35)
        add(x, slap(rng, 350, 2600, 0.004, 0.036 + 0.004 * k), 0.001, 0.62)
        add(x, slap(rng, 500, 1800, 0.006, 0.045), 0.028 + 0.009 * k, 0.28)
        add(x, squelch(rng, 0.34 + 0.03 * k, 1500 - 180 * k, 320, 4.0), 0.012, 0.42)
        cloud(x, rng, 55 + 7 * k, 0.004, 0.34 + 0.04 * k, (0.8, 6.0), 0.23)
        for _ in range(9 + 2 * k):     # flung drops landing afterwards
            at = rng.uniform(0.16, 0.45 + 0.13 * k)
            add(x, bubble(radius_f(rng.uniform(0.7, 2.6)), rng.uniform(0.1, 0.25), 0.001, 0.6),
                at, 0.085 * rng.uniform(0.4, 1) * np.exp(-at))
    else:
        f_lo = [112, 128, 100, 138][k]
        add(x, thump(f_lo * 1.6, f_lo, [0.075, 0.066, 0.092, 0.062][k], 0.008), 0.0, 0.7)
        add(x, slap(rng, 420, 2000 + 150 * k, 0.007, 0.024 + 0.003 * k), 0.002, 0.42)
        add(x, squelch(rng, 0.24 + 0.025 * k, 650 + 160 * k, 1250 - 170 * k, 4.5, 0.012), 0.014 + 0.006 * k, 0.33)
        cloud(x, rng, 24 + 4 * k, 0.006, 0.2 + 0.035 * k, (1.0, 5.0), 0.21)
    return room(x, 'bench', -21)


def jump(rng, v):
    x = np.zeros(n_of(0.62))
    f = [95, 108, 84][v]
    add(x, thump(f, f * 1.85, 0.085, 0.014), 0.0, 0.7)          # body springs: pitch rises
    add(x, squelch(rng, 0.17 + 0.02 * v, 420 + 60 * v, 1700 - 150 * v, 4.5, 0.018), 0.0, 0.45)
    add(x, slap(rng, 500, 2300, 0.008, 0.018), 0.035 + 0.008 * v, 0.3)
    cloud(x, rng, 16 + 3 * v, 0.03 + 0.008 * v, 0.24 + 0.04 * v, (0.8, 3.8), 0.15, dense=0.3, rise=(0.12, 0.25))
    return room(x, 'bench', -23)


def film_snaps(x, rng, t0, t1, count, f0, f1, gain, accel=1.6):
    """Snaps of a film letting go: intervals shrink and pitch climbs."""
    for i in range(count):
        u = i / max(1, count - 1)
        at = t0 + (t1 - t0) * u ** (1 / accel) + rng.normal(0, 0.004)
        f = f0 * (f1 / f0) ** u * rng.uniform(0.85, 1.18)
        n = n_of(0.014)
        s = sweep_bp(noise(rng, n), np.full(n, f), 6.0) * env_ad(n, 0.0007, 0.0028)
        s /= np.abs(s).max() + 1e-9
        a = gain * (0.45 + 0.55 * u) * rng.uniform(0.6, 1.0)
        add(x, s, max(0, at), a * 0.6)
        add(x, bubble(f * 0.8, 0.2, 0.001, 0.7), max(0, at) + 0.0015, a * 0.7)


def pop(rng, f, gain=1.0):
    x = np.zeros(n_of(0.3))
    add(x, bubble(f, 0.25, 0.0012, 0.35), 0.0, 1.0)
    add(x, slap(rng, 500, 2400, 0.002, 0.009, 0.2), 0.0, 0.45)
    add(x, thump(f * 0.38, 90, 0.06, 0.004), 0.0, 0.75)
    return x * gain


def peel(rng, v):
    dur = [0.34, 0.46, 0.27, 0.58][v]
    x = np.zeros(n_of(dur + 0.42))
    count = [15, 20, 12, 25][v]
    film_snaps(x, rng, 0.012, dur, count, [520, 430, 700, 380][v], [2200, 1900, 2900, 1650][v], 0.38)
    n = n_of(dur + 0.05)
    drag = bp(noise(rng, n), 90, 300) * np.linspace(0.15, 1, n) ** 1.5 * (1 + 0.7 * slow_noise(rng, n, 22))
    add(x, ramp_in(ramp_out(drag / np.abs(drag).max(), 0.05), 0.04), 0.0, 0.42)
    add(x, squelch(rng, dur, 380, 1500, 6.0, dur * 0.7, 35), 0.0, 0.2)
    add(x, pop(rng, [560, 500, 690, 440][v]), dur + 0.012, 0.8)
    cloud(x, rng, 18, dur + 0.02, 0.3, (0.7, 2.8), 0.11)
    return room(x, 'bench', -22)


def grab(rng, v):
    suck = [0.13, 0.17, 0.11][v]
    x = np.zeros(n_of(suck + 0.46))
    n = n_of(suck)
    f = np.geomspace([330, 280, 420][v], [1500, 1300, 1900][v], n)
    s = sweep_bp(noise(rng, n), f * (1 + 0.15 * slow_noise(rng, n, 60)), 7.0)
    s *= np.linspace(0, 1, n) ** 1.6
    add(x, ramp_out(s / np.abs(s).max(), 0.006), 0.0, 0.4)
    for i in range(16):                                    # suck gurgle, pitch climbing
        u = (i + rng.uniform(-0.3, 0.3)) / 16
        add(x, bubble(350 * 4 ** max(u, 0) * rng.uniform(0.9, 1.15), 0.22, 0.0015, 0.8),
            max(0, u * suck), 0.07 + 0.12 * max(u, 0))
    add(x, thump([175, 160, 200][v], 105, 0.08, 0.008), suck, 0.7)       # sealed
    add(x, bubble([620, 540, 760][v], 0.08, 0.002, 0.55), suck, 0.5)
    add(x, slap(rng, 400, 1400, 0.004, 0.016), suck, 0.3)
    cloud(x, rng, 16, suck + 0.01, 0.32, (1.0, 3.5), 0.1)
    return room(x, 'bench', -23)


def launch(rng):
    x = np.zeros(n_of(1.15))
    add(x, thump(70, 190, 0.14, 0.035), 0.0, 0.8)
    film_snaps(x, rng, 0.0, 0.13, 12, 500, 2600, 0.3)
    add(x, pop(rng, 430), 0.14, 0.75)
    add(x, squelch(rng, 0.4, 500, 2400, 3.5, 0.02), 0.13, 0.4)
    n = n_of(0.65)
    air = sweep_bp(noise(rng, n), np.geomspace(350, 1300, n), 1.3) * env_ad(n, 0.12, 0.14)
    add(x, ramp_out(air / np.abs(air).max(), 0.2), 0.14, 0.34)
    cloud(x, rng, 34, 0.14, 0.55, (0.8, 4.5), 0.13, rise=(0.12, 0.25))
    return room(x, 'bench', -21)


def charge_squeeze(rng):
    dur = 1.15
    x = np.zeros(n_of(dur + 0.3))
    n = n_of(dur)
    u = np.linspace(0, 1, n)
    body = np.sin(TAU * np.cumsum(82 + 85 * u ** 1.5) / SR)
    body += 0.35 * np.sin(2 * TAU * np.cumsum(82 + 85 * u ** 1.5) / SR)
    body *= (0.25 + 0.75 * u) * (1 + 0.45 * np.sin(TAU * np.cumsum(5 + 12 * u) / SR))
    add(x, ramp_out(ramp_in(body, 0.08), 0.09), 0.0, 0.42)
    f = 300 * 3.6 ** u * (1 + 0.3 * slow_noise(rng, n, 14))
    s = sweep_bp(noise(rng, n), f, 8.0) * np.clip(0.4 + slow_noise(rng, n, 30), 0, None) ** 2 * (0.2 + u)
    add(x, ramp_out(ramp_in(s / np.abs(s).max(), 0.06), 0.1), 0.0, 0.36)
    t = 0.02
    while t < dur:                                         # squeezed bubbles, faster and higher
        uu = t / dur
        add(x, bubble(420 * 3.5 ** uu * rng.uniform(0.8, 1.25), 0.2, 0.0015, 0.75), t,
            (0.07 + 0.13 * uu) * rng.uniform(0.6, 1))
        t += rng.exponential(0.045 - 0.032 * uu) + 0.004
    cloud(x, rng, 10, dur - 0.05, 0.22, (1.0, 3.0), 0.07)
    return room(x, 'bench', -23)


def melt(rng):
    dur = 1.9
    x = np.zeros(n_of(dur + 0.4))
    add(x, thump(150, 62, 0.3, 0.05), 0.02, 0.5)
    add(x, squelch(rng, 1.5, 1300, 220, 4.0, 0.12, 13), 0.0, 0.45)
    for _ in range(130):
        u = rng.random() ** 1.15
        f = 1900 * (300 / 1900) ** u * rng.uniform(0.7, 1.4)
        add(x, bubble(f, rng.uniform(0.08, 0.2), 0.0018, 0.6), 0.02 + u * dur * 0.86,
            0.17 * rng.uniform(0.3, 1) * (1 - 0.55 * u))
    n = n_of(dur)
    g = bp(noise(rng, n), 85, 260) * (1 + 0.8 * slow_noise(rng, n, 9)) * np.linspace(1, 0.2, n)
    add(x, ramp_out(ramp_in(g / np.abs(g).max(), 0.15), 0.4), 0.0, 0.32)
    return room(x, 'bench', -21)


def reform(rng):
    dur = 1.35
    x = np.zeros(n_of(dur + 0.6))
    for i in range(110):
        u = rng.random() ** 0.65
        f = 330 * (1900 / 330) ** u * rng.uniform(0.75, 1.3)
        add(x, bubble(f, rng.uniform(0.15, 0.25), 0.0018, 0.65), u * dur,
            0.14 * rng.uniform(0.3, 1) * (0.3 + 0.7 * u))
    add(x, squelch(rng, dur, 260, 1500, 4.5, dur * 0.75, 17), 0.0, 0.36)
    add(x, thump(70, 145, 0.35, 0.28), dur - 0.45, 0.5)
    add(x, pop(rng, 590), dur, 0.8)
    cloud(x, rng, 16, dur + 0.02, 0.3, (0.8, 3.0), 0.08)
    return room(x, 'bench', -21)


def roll_loop(rng):
    L = 8.0
    n = n_of(L)
    x = np.zeros(n)
    turn = 0.5 * (1 + np.sin(TAU * np.arange(n) / SR * 2.25 + 1.2 * slow_noise(rng, n, 0.8)))  # 18 turns per loop
    low = periodic_noise(rng, n, band_shape(75, 230, 3))
    x += low * 0.055 * (0.55 + 0.7 * turn)
    film = periodic_noise(rng, n, band_shape(350, 1500, 2))
    x += film * 0.011 * np.clip(0.4 + slow_noise(rng, n, 11), 0, None) * (0.4 + turn)
    t = 0.0
    while t < L:
        r = np.exp(rng.uniform(np.log(1.0), np.log(4.5)))
        cadd(x, bubble(radius_f(r), rng.uniform(0.05, 0.2), 0.002, 0.8), t, 0.085 * rng.uniform(0.25, 1) * (r / 4.5) ** 0.3)
        if rng.random() < 0.22:
            cloud(x, rng, 4, t, 0.05, (0.7, 2.0), 0.035, circular=True)
        if rng.random() < 0.16:
            cadd(x, thump(150, 95, 0.05, 0.01), t, 0.11 * rng.uniform(0.5, 1))
        t += rng.exponential(0.07) + 0.018
    return croom(circ_eq(x, 40, 7000), 'bench', -24)


def hurt(rng):
    x = np.zeros(n_of(0.75))
    add(x, thump(215, 88, 0.1, 0.005), 0.0, 0.8)
    add(x, slap(rng, 450, 2500, 0.003, 0.03), 0.0, 0.55)
    n = n_of(0.3)
    u = np.linspace(0, 1, n)
    f = 620 * (240 / 620) ** u * (1 + 0.09 * np.sin(TAU * 27 * u * 0.3))
    s = sweep_bp(noise(rng, n), f, 11.0) * env_ad(n, 0.012, 0.09)     # a wet wince, not a tone
    add(x, ramp_out(s / np.abs(s).max(), 0.05), 0.02, 0.5)
    for i in range(20):
        u = i / 20 + rng.uniform(0, 0.04)
        add(x, bubble(1500 * (380 / 1500) ** u * rng.uniform(0.85, 1.15), 0.07, 0.001, 0.7), 0.01 + u * 0.3,
            0.19 * (1 - 0.5 * u))
    cloud(x, rng, 12, 0.05, 0.25, (0.8, 2.5), 0.08)
    return room(x, 'bench', -22)


def respawn(rng):
    x = np.zeros(n_of(1.7))
    for i in range(80):
        u = rng.random()
        add(x, bubble(500 * 3.6 ** u * rng.uniform(0.85, 1.18), 0.22, 0.002, 0.65), 0.05 + u * 0.75,
            0.11 * rng.uniform(0.3, 1) * np.sin(np.pi * (0.1 + 0.8 * u)))
    for i, f in enumerate([587.33, 739.99, 880.0, 1174.66]):          # D major rising droplets
        add(x, bubble(f, 0.03, 0.004, 0.09), 0.22 + 0.17 * i, 0.2)
    add(x, squelch(rng, 0.8, 300, 1100, 4.0, 0.5, 14), 0.0, 0.3)
    add(x, pop(rng, 520), 0.9, 0.75)
    cloud(x, rng, 14, 0.92, 0.35, (0.8, 2.6), 0.07)
    return room(x, 'glass', -23, 0.9)


def dew(rng, v):
    note = [587.33, 659.25, 739.99, 880.0, 987.77, 1174.66][v]
    x = np.zeros(n_of(0.75))
    add(x, slap(rng, 700, 3200, 0.003, 0.008, 0.2), 0.0, 0.14)
    add(x, bubble(note, 0.11 + 0.012 * v, 0.002, 0.13), 0.004, 0.5)                    # the drop's voice
    add(x, bubble(note * 2.003, 0.11, 0.002, 0.18), 0.012 + 0.004 * v, 0.11)
    add(x, bubble(note * [1.5, 1.335, 1.5, 1.335, 1.5, 1.25][v], 0.09, 0.003, 0.16), 0.07 + 0.009 * v, 0.24)
    add(x, thump(190 + 9 * v, 118 + 6 * v, 0.075, 0.009), 0.006, 0.45)                 # absorbed into the body
    add(x, squelch(rng, 0.2, 500 + 40 * v, 1300, 5.0, 0.03), 0.01, 0.16)
    cloud(x, rng, 17 + v, 0.012, 0.27 + 0.012 * v, (0.7, 2.6), 0.085)
    return room(x, 'glass', -24, 0.5)


def essence(rng, kind):
    x = np.zeros(n_of(1.9))
    n = len(x)
    t = np.arange(n) / SR
    def glass_note(f, at, g, atk=0.12, tau=0.55):
        m = n - n_of(at)
        tt = np.arange(m) / SR
        y = np.sin(TAU * f * tt) + 0.6 * np.sin(TAU * f * 1.0031 * tt) + 0.12 * np.sin(TAU * f * 2.32 * tt)
        add(x, y * env_ad(m, atk, tau), at, g)
    add(x, thump(180, 100, 0.12, 0.012), 0.0, 0.5)
    cloud(x, rng, 22, 0.01, 0.35, (1.0, 4.0), 0.11)
    if kind == 'honey':          # thick and slow: big heavily-viscous bubbles, warm low chord
        for i in range(28):
            u = i / 28
            add(x, bubble(rng.uniform(230, 520) * (1 + 0.5 * u), 0.25, 0.008, 1.5), 0.05 + u * 0.8 + rng.uniform(0, 0.04),
                0.17 * rng.uniform(0.5, 1))
        add(x, squelch(rng, 0.9, 300, 620, 6.0, 0.25, 8), 0.02, 0.36)
        for f, at in [(293.66, 0.12), (369.99, 0.27), (440.0, 0.42)]:
            glass_note(f, at, 0.075, 0.2)
    elif kind == 'frost':        # freezing: crackle of tiny ice plates then bright ring
        for i in range(55):
            at = 0.05 + (rng.random() ** 0.7) * 0.75
            f = rng.uniform(2600, 7800)
            add(x, modal([f, f * 1.47, f * 2.09], [1, .5, .3], [110, 160, 220], 0.07, rng, 0.25, 0.1, (2500, 9000)),
                at, 0.075 * rng.uniform(0.3, 1))
        for f, at in [(1174.66, 0.1), (1661.22, 0.3), (2349.32, 0.5)]:
            glass_note(f, at, 0.07, 0.03, 0.4)
        add(x, squelch(rng, 0.45, 1800, 600, 5.0), 0.0, 0.25)
    else:                        # glow: warm swell of glass, lydian shimmer
        for f, at in [(587.33, 0.08), (739.99, 0.2), (830.61, 0.34), (880.0, 0.48), (1479.98, 0.62)]:
            glass_note(f, at, 0.085, 0.22, 0.6)
        for i in range(30):
            u = rng.random()
            add(x, bubble(1000 * 3 ** u, 0.2, 0.003, 0.3), 0.15 + u * 0.9, 0.035)
        add(x, squelch(rng, 0.6, 500, 1900, 6.0, 0.2), 0.02, 0.18)
    ramp_out(x, 0.6)
    return room(x, 'glass', -20, 0.9)


def frost_clink(rng, v):
    x = np.zeros(n_of(0.7))
    f0 = [1720, 2230, 1390][v]
    ratios = np.array([1, 1.013, 1.58, 2.24, 2.27, 2.92, 3.5, 4.12, 4.9, 5.65, 6.4, 7.3, 8.2, 9.1])
    f = f0 * ratios * rng.uniform(0.985, 1.015, len(ratios))
    a = rng.uniform(0.35, 1.0, len(f)) / ratios ** 0.55
    d = 14 + 9e-7 * f ** 2
    add(x, modal(f, a, d, 0.65, rng, 0.45, 0.3, (1500, 9000)), 0.0, 0.8)
    if v:                                                  # second bounce
        add(x, modal(f * 1.06, a, d * 1.4, 0.4, rng, 0.4, 0.2, (2000, 9000)), 0.055 + 0.03 * v, 0.28)
    add(x, thump(230, 150, 0.035, 0.003), 0.0, 0.35)      # the rigid body behind the ring
    return room(x, 'bench', -20)


def salt_fizz(rng):
    x = np.zeros(n_of(1.8))
    n = n_of(1.55)
    u = np.linspace(0, 1, n)
    t = 0.0
    while t < 1.5:
        s = np.exp(-t / 0.65) * min(1.0, t / 0.05 + 0.2)
        add(x, bubble(np.exp(rng.uniform(np.log(1800), np.log(8500))), rng.uniform(0.05, 0.2), 0.0004, 0.9),
            t, 0.17 * rng.uniform(0.2, 1) * (0.35 + s))
        t += rng.exponential(0.0042 + 0.012 * t)
    for _ in range(45):                                    # the jelly shrivelling under it
        at = rng.random() ** 1.6 * 1.25
        add(x, bubble(rng.uniform(380, 1300), 0.18, 0.0015, 0.8), at, 0.13 * np.exp(-at / 0.8))
    add(x, thump(160, 100, 0.11, 0.015), 0.0, 0.42)
    body = bp(noise(rng, n), 110, 320) * np.exp(-u * 3) * (1 + 0.6 * slow_noise(rng, n, 17))
    add(x, ramp_in(ramp_out(body / np.abs(body).max(), 0.3), 0.04), 0.0, 0.24)
    hiss = bp(noise(rng, n), 3000, 9500) * np.exp(-u * 3.4) * np.clip(0.5 + slow_noise(rng, n, 45), 0, None) ** 2
    add(x, ramp_in(ramp_out(hiss / np.abs(hiss).max(), 0.3), 0.03), 0.0, 0.14)
    return room(x, 'bench', -23)


SOUNDS = {}
for i in range(4):
    SOUNDS['splat_soft_%d' % (i + 1)] = ('jelly', lambda r, i=i: splat(r, i, False), -6)
    SOUNDS['splat_hard_%d' % (i + 1)] = ('jelly', lambda r, i=i: splat(r, i, True), -2)
    SOUNDS['peel_%d' % (i + 1)] = ('jelly', lambda r, i=i: peel(r, i), -9)
for i in range(3):
    SOUNDS['jump_%d' % (i + 1)] = ('jelly', lambda r, i=i: jump(r, i), -8)
    SOUNDS['grab_%d' % (i + 1)] = ('jelly', lambda r, i=i: grab(r, i), -9)
    SOUNDS['frost_clink_%d' % (i + 1)] = ('jelly', lambda r, i=i: frost_clink(r, i), -9)
for i in range(6):
    SOUNDS['dew_%d' % (i + 1)] = ('dew', lambda r, i=i: dew(r, i), -8)
for k in ('honey', 'frost', 'glow'):
    SOUNDS['essence_' + k] = ('dew', lambda r, k=k: essence(r, k), -5)
for nm, fn, g in [('launch', launch, -4), ('charge_squeeze', charge_squeeze, -10), ('melt', melt, -6),
                  ('reform', reform, -6), ('hurt', hurt, -4), ('respawn', respawn, -6), ('salt_fizz', salt_fizz, -6)]:
    SOUNDS[nm] = ('jelly', fn, g)
SOUNDS['roll_loop'] = ('jelly', roll_loop, -18)
