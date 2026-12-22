"""Shared synthesis primitives. Everything is seeded; nothing is sampled."""
import zlib
import numpy as np
from scipy import signal

SR = 48000
TAU = 2 * np.pi


def rng_for(name):
    return np.random.default_rng(zlib.crc32(name.encode()) + 1221)


def n_of(sec):
    return int(round(sec * SR))


def tvec(sec):
    return np.arange(n_of(sec)) / SR


def db(x):
    return 10 ** (x / 20.0)


def add(buf, seg, at, gain=1.0):
    """Mix seg into buf at time `at` (s); grows nothing, truncates the overhang."""
    i = max(0, n_of(at))
    if i >= len(buf):
        return
    m = min(len(seg), len(buf) - i)
    buf[i:i + m] += seg[:m] * gain


def cadd(buf, seg, at, gain=1.0):
    """Circular mix: the overhang wraps to the start, so loops are seamless by construction."""
    n = len(buf)
    i = n_of(at) % n
    pos = 0
    while pos < len(seg):
        m = min(len(seg) - pos, n - i)
        buf[i:i + m] += seg[pos:pos + m] * gain
        pos += m
        i = 0


def ramp_in(x, sec):
    m = min(len(x), max(2, n_of(sec)))
    x[:m] *= np.sin(np.linspace(0, np.pi / 2, m)) ** 2
    return x


def ramp_out(x, sec):
    m = min(len(x), max(2, n_of(sec)))
    x[-m:] *= np.cos(np.linspace(0, np.pi / 2, m)) ** 2
    return x


def env_ad(n, attack, tau):
    """Raised-cosine attack, exponential decay."""
    t = np.arange(n) / SR
    e = np.exp(-np.maximum(t - attack, 0) / tau)
    a = t < attack
    e[a] = np.sin(0.5 * np.pi * t[a] / attack) ** 2
    return e


def sos(kind, f, order=2):
    return signal.butter(order, f, btype=kind, fs=SR, output='sos')


def lp(x, f, order=2):
    return signal.sosfilt(sos('lowpass', f, order), x)


def hp(x, f, order=2):
    return signal.sosfilt(sos('highpass', f, order), x)


def bp(x, lo, hi, order=2):
    return signal.sosfilt(sos('bandpass', [lo, hi], order), x)


def noise(rng, n):
    return rng.standard_normal(n)


def periodic_noise(rng, n, shape):
    """Noise that is exactly periodic over n samples. shape(f) -> amplitude. Unit RMS."""
    f = np.fft.rfftfreq(n, 1 / SR)
    spec = (rng.standard_normal(len(f)) + 1j * rng.standard_normal(len(f))) * shape(f)
    spec[0] = 0
    x = np.fft.irfft(spec, n)
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-12)


def band_shape(lo, hi, order=2, tilt=0.0):
    def shape(f):
        f = np.maximum(f, 1.0)
        g = 1 / np.sqrt(1 + (lo / f) ** (2 * order)) / np.sqrt(1 + (f / hi) ** (2 * order))
        return g * (f / 1000.0) ** tilt
    return shape


def slow_noise(rng, n, rate):
    """Periodic smooth random curve in about [-1, 1], with `rate` Hz of movement."""
    x = periodic_noise(rng, n, lambda f: np.exp(-(f / rate) ** 2))
    return np.clip(x / 2.0, -1, 1)


def sweep_bp(x, freqs, q, block=64):
    """Band-pass whose centre follows freqs (array, len(x)); state carried between blocks."""
    y = np.empty_like(x)
    zi = np.zeros(2)
    for i in range(0, len(x), block):
        f = float(np.clip(freqs[i], 30, SR * 0.45))
        w = TAU * f / SR
        al = np.sin(w) / (2 * q)
        b = np.array([al, 0, -al]) / (1 + al)
        a = np.array([1, -2 * np.cos(w) / (1 + al), (1 - al) / (1 + al)])
        y[i:i + block], zi = signal.lfilter(b, a, x[i:i + block], zi=zi)
    return y


# ---------------------------------------------------------------- physical events
def bubble(f0, rise=0.15, attack=0.0008, damp_scale=1.0, phase=0.0):
    """Minnaert bubble with van den Doel damping d = 0.13 f + 0.0072 f^1.5 (1/s).

    rise is the fractional pitch increase reached over the bubble's life.
    """
    d = (0.13 * f0 + 0.0072 * f0 ** 1.5) * damp_scale
    n = n_of(min(1.2, 7.0 / d) + attack)
    t = np.arange(n) / SR
    f = f0 * (1 + rise * np.minimum(t * d / 3.0, 1.6))
    y = np.sin(TAU * np.cumsum(f) / SR + phase) * np.exp(-d * t)
    return ramp_in(ramp_out(y, 0.002), attack)


def radius_f(r_mm):
    return 3.26 / (r_mm * 1e-3)


def cloud(buf, rng, count, start, spread, r_mm, gain, dense=0.35, rise=(0.05, 0.25),
          damp=(0.55, 1.0), circular=False, amp_exp=0.7, fall=1.0):
    """A cloud of bubbles. Onsets are Poisson-like, `dense` of them packed at the start."""
    lo, hi = r_mm
    put = cadd if circular else add
    for _ in range(count):
        if rng.random() < dense:
            at = start + rng.exponential(0.014)
            u = 0.0
        else:
            u = rng.random() ** 1.5
            at = start + u * spread
        r = np.exp(rng.uniform(np.log(lo), np.log(hi)))
        a = (r / hi) ** amp_exp * rng.uniform(0.35, 1.0) * (1 - 0.6 * fall * u)
        b = bubble(radius_f(r), rng.uniform(*rise), rng.uniform(0.0007, 0.002),
                   rng.uniform(*damp), rng.uniform(-0.3, 0.3))
        put(buf, b, at, gain * a)


def thump(f_start, f_end, dur, attack=0.006, harm=0.25):
    """Soft low body: a pitch-falling resonance."""
    n = n_of(dur * 2.2)
    t = np.arange(n) / SR
    f = f_end + (f_start - f_end) * np.exp(-t / (dur * 0.35))
    ph = TAU * np.cumsum(f) / SR
    y = np.sin(ph) + harm * np.sin(2 * ph + 0.6) * np.exp(-t / (dur * 0.3))
    return ramp_out(y * env_ad(n, attack, dur * 0.42), dur * 0.5)


def slap(rng, lo=400, hi=2500, attack=0.005, tau=0.028, wobble=0.6):
    """Band-limited flesh contact with a soft attack and a fluttering film."""
    n = n_of(attack + tau * 7)
    x = bp(noise(rng, n), lo, hi)
    mod = 1 + wobble * slow_noise(rng, n, 90)
    y = x * mod * env_ad(n, attack, tau)
    return ramp_out(y / (np.abs(y).max() + 1e-9), tau)


def squelch(rng, dur, f_a, f_b, q=5.0, attack=0.008, flutter=28, depth=0.9):
    """Wet film moving: noise through a wandering resonance with stuttering amplitude."""
    n = n_of(dur)
    t = np.linspace(0, 1, n)
    f = f_a * (f_b / f_a) ** t * (1 + 0.35 * slow_noise(rng, n, flutter * 0.6))
    y = sweep_bp(noise(rng, n), f, q)
    am = np.clip(0.55 + depth * slow_noise(rng, n, flutter), 0, None) ** 2
    e = env_ad(n, attack, dur * 0.33)
    y = y * am * e
    return ramp_out(y / (np.abs(y).max() + 1e-9), dur * 0.3)


def modal(freqs, amps, decays, dur, rng, contact_ms=2.5, contact_noise=0.15, noise_band=(300, 5000)):
    """Modal bank excited by a half-sine contact pulse (longer contact = softer striker)."""
    n = n_of(dur)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for f, a, r in zip(freqs, amps, decays):
        if f > 0.45 * SR:
            continue
        m = min(n, n_of(min(dur, 8.0 / r)))
        y[:m] += a * np.sin(TAU * f * t[:m] + rng.uniform(-0.2, 0.2)) * np.exp(-r * t[:m])
    k = max(8, n_of(contact_ms * 1e-3))
    pulse = np.sin(np.linspace(0, np.pi, k)) ** 1.5
    y = signal.fftconvolve(y, pulse / pulse.sum())[:n]
    y /= np.abs(y).max() + 1e-9
    if contact_noise:
        m = n_of(contact_ms * 4e-3 + 0.004)
        c = bp(noise(rng, m), *noise_band) * env_ad(m, contact_ms * 0.5e-3, contact_ms * 0.8e-3)
        y[:m] += contact_noise * c / (np.abs(c).max() + 1e-9)
    return ramp_in(ramp_out(y, dur * 0.25), 0.0008)


# ---------------------------------------------------------------- rooms
def make_ir(kind):
    rng = rng_for('ir_' + kind)
    if kind == 'glass':      # large glasshouse: bright, 1.8 s, dense early reflections
        rt, dur, early, span, pre = (1.8, 1.7, 1.15), 2.0, 70, 0.085, 0.008
    else:                    # under the bench: dark, 0.6 s
        rt, dur, early, span, pre = (0.65, 0.5, 0.22), 0.75, 30, 0.028, 0.002
    out = []
    for ch in range(2):
        n = n_of(dur)
        t = np.arange(n) / SR
        w = noise(rng, n)
        bands = [lp(w, 500), bp(w, 500, 3500), hp(w, 3500)]
        tail = sum(b * np.exp(-6.9 * t / r) for b, r in zip(bands, rt))
        tail = ramp_in(tail, span * 0.7)
        tail[:n_of(pre)] = 0
        tail *= 1.0 / np.sqrt(np.sum(tail ** 2))
        er = np.zeros(n)
        for _ in range(early):
            d = pre + rng.random() ** 1.3 * span
            er[n_of(d)] += rng.choice([-1, 1]) * rng.uniform(0.3, 1.0) * np.exp(-d / (span * 0.7))
        er = lp(er, 9000 if kind == 'glass' else 2200)
        er *= 0.7 / np.sqrt(np.sum(er ** 2))
        ir = tail + er
        out.append(ramp_out(ir / np.sqrt(np.sum(ir ** 2)), 0.1))
    return np.stack(out, 1)


_IR = {}


def ir(kind):
    if kind not in _IR:
        _IR[kind] = make_ir(kind)
    return _IR[kind]


def room(x, kind='bench', wet=-22.0, tail=None):
    """Mono one-shot through a room; keeps the dry sound close."""
    h = ir(kind)[:, 0]
    w = signal.fftconvolve(x, h)
    out = w * db(wet)
    out[:len(x)] += x
    if tail is not None:
        out = out[:len(x) + n_of(tail)]
        ramp_out(out, tail)
    return out


def croom(x, kind, wet):
    """Circular (loop-safe) room. x is mono or (n,2); returns the same channel count."""
    h = ir(kind)
    mono = x.ndim == 1
    X = x[:, None] if mono else x
    n = len(X)
    out = X.copy()
    for c in range(X.shape[1]):
        k = np.zeros(n)
        cadd(k, h[:, c], 0.0)
        out[:, c] += db(wet) * np.fft.irfft(np.fft.rfft(X[:, c]) * np.fft.rfft(k), n)
    return out[:, 0] if mono else out


def circ_eq(x, lo=None, hi=None, order=2):
    """Zero-phase periodic EQ for loops."""
    n = len(x)
    f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1e-3)
    g = np.ones_like(f)
    if lo:
        g /= np.sqrt(1 + (lo / f) ** (2 * order))
    if hi:
        g /= np.sqrt(1 + (f / hi) ** (2 * order))
    g[0] = 0
    if x.ndim == 1:
        return np.fft.irfft(np.fft.rfft(x) * g, n)
    return np.fft.irfft(np.fft.rfft(x, axis=0) * g[:, None], n, axis=0)
