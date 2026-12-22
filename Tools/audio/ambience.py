"""Two stereo room ambiences, periodic by construction."""
import numpy as np
from dsp import *


def pan_add(buf, y, at, pan, gain):
    cadd(buf[:, 0], y, at, gain * np.cos(pan * np.pi / 2))
    cadd(buf[:, 1], y, at, gain * np.sin(pan * np.pi / 2))


def bird_phrase(rng, kind):
    """A distant songbird: short whistled syllables with harmonics."""
    y = np.zeros(n_of(2.2))
    base = [3100, 2400, 3900][kind]
    t = 0.0
    for i in range(int(rng.integers(3, 7))):
        d = rng.uniform(0.05, 0.13)
        n = n_of(d)
        u = np.linspace(0, 1, n)
        f0 = base * rng.uniform(0.82, 1.18)
        f1 = f0 * rng.uniform(0.75, 1.35)
        f = f0 + (f1 - f0) * u ** rng.uniform(0.5, 2) + (160 * np.sin(TAU * 38 * u * d) if kind == 1 else 0)
        ph = TAU * np.cumsum(f) / SR
        s = (np.sin(ph) + 0.18 * np.sin(2 * ph)) * np.sin(np.pi * u) ** 1.6
        add(y, s, t, rng.uniform(0.5, 1))
        t += d + rng.uniform(0.03, 0.14)
    return lp(y, 4200)


def drip(rng, f, splash=True):
    y = np.zeros(n_of(0.35))
    add(y, bubble(f, 0.16, 0.0015, 0.28), 0.006, 1.0)
    if splash:
        add(y, slap(rng, 1500, 6000, 0.001, 0.004, 0.2), 0.0, 0.18)
        add(y, thump(210, 160, 0.025, 0.003), 0.0, 0.14)
    for _ in range(3):
        add(y, bubble(rng.uniform(2500, 5500), 0.12, 0.001, 0.6), rng.uniform(0.02, 0.09), 0.07)
    return y


def glasshouse(rng):
    L = 56.0
    n = n_of(L)
    dry = np.zeros((n, 2))
    far = np.zeros((n, 2))
    for c in range(2):                                     # warm still air, decorrelated
        swell = 1 + 0.3 * slow_noise(rng, n, 0.12)
        dry[:, c] += periodic_noise(rng, n, band_shape(45, 380, 2, -0.6)) * 0.0065 * swell
        dry[:, c] += periodic_noise(rng, n, band_shape(900, 3500, 2, -0.8)) * 0.00045 * swell
    for at in [2.5, 8.9, 14.2, 21.7, 24.1, 31.0, 38.6, 41.2, 49.8]:    # birds beyond the panes
        k = int(rng.integers(0, 3))
        pan_add(far, bird_phrase(rng, k), at + rng.uniform(-0.8, 0.8), rng.uniform(0.1, 0.9), 0.016 * rng.uniform(0.45, 1))
    for i in range(3):                                     # three leaking joints, each its own pitch and pace
        f = [1240, 1710, 940][i]
        pan = [0.22, 0.74, 0.52][i]
        t = rng.uniform(0, 4)
        while t < L - 1.5:
            g = 0.055 * rng.uniform(0.45, 1) * [1, 0.6, 0.8][i]
            pan_add(dry, drip(rng, f * rng.uniform(0.95, 1.06)), t, pan, g * 0.45)
            pan_add(far, drip(rng, f * rng.uniform(0.95, 1.06)), t, pan, g * 0.55)
            t += [6.3, 8.7, 11.9][i] * rng.uniform(0.75, 1.25)
    for at in [5.6, 17.3, 18.0, 29.4, 36.2, 44.9, 45.5, 52.7]:          # iron frame warming
        f = rng.uniform(640, 1500)
        y = modal([f, f * 2.76, f * 5.4, f * 1.51, f * 3.9], [1, .6, .3, .4, .2], [28, 45, 75, 35, 60], 0.35, rng, 0.8, 0.15)
        pan_add(far, y, at + rng.uniform(-0.4, 0.4), rng.uniform(0.05, 0.95), 0.028 * rng.uniform(0.4, 1))
    for at in [7.0, 19.5, 27.3, 34.8, 47.1, 54.6]:                      # a leaf stirring
        pan = rng.uniform(0.1, 0.9)
        for _ in range(70):
            m = n_of(0.02)
            g = bp(noise(rng, m), 1200, 6000) * env_ad(m, 0.002, 0.004)
            pan_add(dry, g, at + rng.beta(2, 2) * 1.4, np.clip(pan + rng.normal(0, 0.05), 0, 1), 0.0032 * rng.random())
    mix = dry + croom(dry, 'glass', -16) - dry + croom(far, 'glass', -2) - far * 0.55
    return circ_eq(mix, 35, 11000)


def underworks(rng):
    L = 48.0
    n = n_of(L)
    t = np.arange(n) / SR
    dry = np.zeros((n, 2))
    far = np.zeros((n, 2))
    for c in range(2):
        dry[:, c] += periodic_noise(rng, n, band_shape(35, 210, 2, -0.8)) * 0.013 * (1 + 0.35 * slow_noise(rng, n, 0.1))
    for f, a, rate, pan in [(73.0, 1.0, 3, 0.4), (110.0, 0.55, 5, 0.6), (146.5, 0.35, 4, 0.5), (219.0, 0.16, 7, 0.45), (293.5, 0.07, 9, 0.55)]:
        fq = round(f * L) / L                              # whole cycles per loop
        y = np.sin(TAU * fq * t + rng.uniform(0, 6)) * (1 + 0.45 * np.sin(TAU * rate * t / L + rng.uniform(0, 6)))
        dry[:, 0] += 0.0085 * a * np.cos(pan * np.pi / 2) * y
        dry[:, 1] += 0.0085 * a * np.sin(pan * np.pi / 2) * y
    for f, pan, gap, g in [(780, 0.2, 3.7, 0.13), (1130, 0.8, 5.3, 0.085), (560, 0.6, 9.1, 0.11), (1900, 0.35, 7.0, 0.04)]:
        tt = rng.uniform(0, gap)
        while tt < L - 1:
            pan_add(dry, drip(rng, f * rng.uniform(0.94, 1.07)), tt, pan, g * rng.uniform(0.4, 1))
            tt += gap * rng.uniform(0.6, 1.4)
    for c, pan in ((0, 0.35), (1, 1.0)):                   # far trickle, mostly to the right
        y = np.zeros(n)
        tt = 0.0
        while tt < L:
            cadd(y, bubble(np.exp(rng.uniform(np.log(600), np.log(2600))), 0.12, 0.0015, 0.7), tt, 0.0065 * pan * rng.uniform(0.2, 1))
            tt += rng.exponential(1 / 55.0)
        far[:, c] += circ_eq(y, 300, 1800)
    for at in [6.0, 22.5, 39.0]:                           # pipe knock far off
        y = modal([182, 502, 985, 1630, 410, 760], [1, .6, .35, .15, .4, .3], [7, 11, 18, 30, 9, 14], 1.2, rng, 5.0, 0.05)
        pan_add(far, y, at + rng.uniform(-1, 1), rng.uniform(0.15, 0.85), 0.03)
    mix = croom(dry, 'bench', -9) + croom(far, 'glass', -8)
    return circ_eq(mix, 30, 7500)


SOUNDS = {'amb_glasshouse_loop': ('ambience', glasshouse, -16),
          'amb_underworks_loop': ('ambience', underworks, -16)}
