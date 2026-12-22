"""Theme and variations: felt piano, bowed glass, kalimba, soft strings. 72 bpm, D major/lydian."""
import numpy as np
from scipy.signal import fftconvolve
from dsp import *

BEAT = 60.0 / 72
BAR = 4 * BEAT
NAMES = {'C': 0, 'C#': 1, 'D': 2, 'D#': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'A': 9, 'A#': 10, 'B': 11}


def hz(n):
    name, octv = n[:-1], int(n[-1])
    return 440.0 * 2 ** ((NAMES[name] + 12 * (octv + 1) - 69) / 12.0)


def piano(rng, note, vel, held):
    """Felt piano: stretched soft partials, detuned string pair, two-stage decay, hammer thud."""
    f0 = hz(note)
    tau = np.clip(3.2 * (220 / f0) ** 0.45, 0.9, 5.0)
    dur = min(held + 2.2, tau * 4.5)
    n = n_of(dur)
    t = np.arange(n) / SR
    y = np.zeros(n)
    B = 0.00035 * (f0 / 262) ** 0.8
    bright = 1200 + 2300 * vel + 0.9 * f0
    for k in range(1, 15):
        fk = f0 * k * np.sqrt(1 + B * k * k)
        if fk > 9000:
            break
        a = (1.0 / k ** 1.25) * np.exp(-(fk / bright) ** 1.6) * (0.35 + 0.65 * abs(np.sin(np.pi * k / 7.7)) if k > 1 else 1.0)
        tk = tau / (1 + 0.32 * (k - 1))
        dec = 0.62 * np.exp(-t / (tk * 0.28)) + 0.38 * np.exp(-t / (tk * 1.35))
        for det in (-0.55, 0.7):
            y += 0.5 * a * dec * np.sin(TAU * fk * 2 ** ((det + rng.uniform(-0.2, 0.2)) / 1200) * t + rng.uniform(0, 0.5))
    y = ramp_in(y, 0.011 - 0.005 * vel)
    m = n_of(0.05)
    ham = lp(noise(rng, m), 500 + 900 * vel) * env_ad(m, 0.003, 0.008)
    y[:m] += ham / np.abs(ham).max() * 0.09 * vel
    rel = n_of(held)
    if rel < n:                                            # damper (felt, gentle)
        y[rel:] *= np.exp(-np.arange(n - rel) / SR / 0.7)
    return ramp_out(y, 0.3) * vel ** 1.4


def kalimba(rng, note, vel):
    f0 = hz(note)
    n = n_of(2.4)
    t = np.arange(n) / SR
    y = np.sin(TAU * f0 * t) * np.exp(-t * 2.2) + 0.18 * np.sin(TAU * f0 * 1.003 * t) * np.exp(-t * 1.5)
    y += 0.2 * np.sin(TAU * f0 * 6.27 * t) * np.exp(-t * 17) + 0.07 * np.sin(TAU * f0 * 2.01 * t) * np.exp(-t * 6)
    y = ramp_in(y, 0.004)
    m = n_of(0.02)
    click = bp(noise(rng, m), 900, 4000) * env_ad(m, 0.001, 0.003)
    y[:m] += click / np.abs(click).max() * 0.07
    y[:n_of(0.2)] += 0.16 * modal([185, 410], [1, .5], [28, 45], 0.2, rng, 3, 0)
    return ramp_out(y, 0.5) * vel


def glass(rng, note, vel, dur):
    """Bowed glass harmonica: near-sine with slow beating, finger noise, long swell."""
    f0 = hz(note)
    n = n_of(dur + 1.8)
    t = np.arange(n) / SR
    vib = 1 + 0.0018 * np.sin(TAU * rng.uniform(3.2, 4.6) * t + rng.uniform(0, 6)) * np.minimum(t / 1.5, 1)
    ph = TAU * np.cumsum(f0 * vib) / SR
    y = np.sin(ph) + 0.55 * np.sin(ph * 1.0022 + 1.3) + 0.07 * np.sin(2.0 * ph) + 0.035 * np.sin(2.32 * ph)
    rub = sweep_bp(noise(rng, n), np.full(n, f0 * 2), 14.0)
    y += 0.05 * rub / (np.abs(rub).max() + 1e-9)
    env = np.minimum(t / 1.6, 1) ** 1.6
    r = n_of(dur)
    env[r:] *= np.exp(-(t[r:] - dur) / 0.55)
    return ramp_out(y * env, 0.4) * vel * 0.6


def strings(rng, note, vel, dur):
    f0 = hz(note)
    n = n_of(dur + 1.6)
    t = np.arange(n) / SR
    y = np.zeros((n, 2))
    for i, cents in enumerate([-9, -4, 0, 5, 10]):
        vib = 1 + 0.0035 * np.sin(TAU * rng.uniform(4.4, 5.8) * t + rng.uniform(0, 6))
        ph = TAU * np.cumsum(f0 * 2 ** (cents / 1200) * vib) / SR + rng.uniform(0, 6)
        s = np.zeros(n)
        for k in range(1, 10):
            if f0 * k > 5000:
                break
            s += np.sin(k * ph) / k ** 1.3 * np.exp(-(f0 * k / 1900) ** 2)
        pan = [0.1, 0.7, 0.5, 0.3, 0.9][i]
        y[:, 0] += s * np.cos(pan * np.pi / 2)
        y[:, 1] += s * np.sin(pan * np.pi / 2)
    env = np.minimum(t / 1.3, 1) ** 1.4
    r = n_of(dur)
    env[r:] *= np.exp(-(t[r:] - dur) / 0.5)
    env = ramp_out(env, 0.4)
    return y * env[:, None] * vel * 0.22


# ---------------------------------------------------------------- the theme (beats within a bar)
# question: rises and stops on the open E after the lydian G#; answer: same start, lands on D
QUESTION = [[('F#4', 0, 1.5), ('A4', 1.5, .5), ('B4', 2, 2)],
            [('A4', 0, 1), ('F#4', 1, 1), ('E4', 2, 2)],
            [('F#4', 0, 1), ('A4', 1, 1), ('D5', 2, 1.5), ('B4', 3.5, .5)],
            [('G#4', 0, 1.5), ('E4', 1.5, 2.5)]]
ANSWER = [[('F#4', 0, 1.5), ('A4', 1.5, .5), ('B4', 2, 2)],
          [('D5', 0, 1), ('E5', 1, 1), ('B4', 2, 2)],
          [('A4', 0, 1.5), ('F#4', 1.5, .5), ('E4', 2, 2)],
          [('D4', 0, 4)]]
CH_Q = [('D2', ['A2', 'F#3', 'C#4']), ('B1', ['F#3', 'A3', 'D4']), ('G2', ['D3', 'B3', 'C#4']), ('E2', ['B2', 'G#3', 'F#4'])]
CH_A = [('D2', ['A2', 'F#3', 'E4']), ('G2', ['D3', 'B3', 'F#4']), ('A2', ['E3', 'B3', 'C#4']), ('D2', ['A2', 'F#3', 'E4'])]


class Score:
    def __init__(self, rng, bars, circular=True, length=None):
        self.rng, self.circ = rng, circular
        n = n_of(length or bars * BAR)
        self.bus = {k: np.zeros((n, 2)) for k in ('piano', 'kal', 'pad')}

    def put(self, bus, y, at, pan, gain=1.0):
        at += self.rng.choice([-1, 1]) * self.rng.uniform(0.008, 0.022)     # humanise
        if self.circ:
            at %= len(self.bus[bus]) / SR
        else:
            at = max(at, 0.0)
        f = cadd if self.circ else add
        if y.ndim == 1:
            f(self.bus[bus][:, 0], y, at, gain * np.cos(pan * np.pi / 2))
            f(self.bus[bus][:, 1], y, at, gain * np.sin(pan * np.pi / 2))
        else:
            f(self.bus[bus][:, 0], y[:, 0], at, gain)
            f(self.bus[bus][:, 1], y[:, 1], at, gain)

    def p(self, note, bar, beat, beats, vel):
        v = float(np.clip(vel * self.rng.uniform(0.88, 1.12), 0.1, 1))
        pan = float(np.clip(0.5 + np.log2(hz(note) / 294) * 0.13, 0.2, 0.8))
        self.put('piano', piano(self.rng, note, v, beats * BEAT + 0.35), bar * BAR + beat * BEAT, pan, 0.3)

    def k(self, note, bar, beat, vel):
        v = vel * self.rng.uniform(0.85, 1.12)
        self.put('kal', kalimba(self.rng, note, v), bar * BAR + beat * BEAT, self.rng.uniform(0.62, 0.78), 0.14)

    def g(self, note, bar, beat, beats, vel, pan):
        self.put('pad', glass(self.rng, note, vel, beats * BEAT), bar * BAR + beat * BEAT, pan, 0.07)

    def s(self, note, bar, beat, beats, vel):
        self.put('pad', strings(self.rng, note, vel, beats * BEAT), bar * BAR + beat * BEAT, 0.5, 0.09)

    def left(self, chord, bar, vel=0.34, rolled=0.16):
        low, upper = chord
        self.p(low, bar, 0, 4, vel + 0.04)
        for i, nt in enumerate(upper):                     # voicing varies each time
            if self.rng.random() < 0.85 or i == 1:
                self.p(nt, bar, 0.5 + i * (0.5 + rolled * self.rng.uniform(0, 1)), 3.2 - 0.5 * i, vel - 0.07)

    def melody(self, phrase, start, vel=0.56, octave=0, inst='p'):
        for b, bar in enumerate(phrase):
            for i, (nt, beat, beats) in enumerate(bar):
                nt2 = nt[:-1] + str(int(nt[-1]) + octave)
                v = vel + (0.05 if beat == 0 else 0) - 0.03 * (i == len(bar) - 1)
                if inst == 'p':
                    self.p(nt2, start + b, beat, beats, v)
                else:
                    self.k(nt2, start + b, beat, v)

    def mix(self, pad_db=0.0, wet=-9.0):
        pn = self.bus['piano']
        # sympathetic resonance: undamped strings of the scale answering the piano
        th = np.arange(n_of(2.6)) / SR
        h = np.zeros(len(th))
        for nt in ('D3', 'A3', 'D4', 'E4', 'F#4', 'A4', 'B4', 'D5'):
            h += np.sin(TAU * hz(nt) * th + self.rng.uniform(0, 6)) * np.exp(-th / self.rng.uniform(0.6, 1.0))
        h = ramp_in(h, 0.03)
        h /= np.sqrt(np.sum(h ** 2))
        res = np.zeros_like(pn)
        for c in range(2):
            w = fftconvolve(pn[:, c], h)
            if self.circ:
                cadd(res[:, c], w, 0)
            else:
                res[:, c] = w[:len(pn)]
        x = pn + db(-23) * res + self.bus['kal'] + db(pad_db) * self.bus['pad']
        if self.circ:
            return circ_eq(croom(x, 'glass', wet), 38, 10000)
        ir_ = ir('glass')
        for c in range(2):
            x[:, c] += db(wet) * fftconvolve(x[:, c], ir_[:, c])[:len(x)]
            x[:, c] = hp(lp(x[:, c], 10000), 38)
        return x


def explore(rng):
    s = Score(rng, 28)
    pads = lambda bar, a, b, v=0.7: (s.g(a, bar, 0, 4.2, v, 0.3), s.g(b, bar, 0.3, 3.9, v * 0.8, 0.72))
    pads(0, 'A4', 'E5', 0.8); pads(1, 'F#4', 'C#5', 0.7)
    s.p('D2', 0, 0, 7, 0.28); s.k('E5', 1, 2, 0.4); s.k('A5', 1, 2.75, 0.3)
    # A: theme, sparse
    for i in range(4):
        s.left(CH_Q[i], 2 + i); s.left(CH_A[i], 6 + i)
    s.melody(QUESTION, 2); s.melody(ANSWER, 6)
    for bar, a, b in [(4, 'B4', 'F#5'), (5, 'G#4', 'E5'), (8, 'B4', 'E5'), (9, 'F#4', 'A4')]:
        pads(bar, a, b, 0.55)
    # B: kalimba asks, piano answers with space
    pads(10, 'D5', 'A5', 0.6); pads(11, 'B4', 'F#5', 0.6); pads(12, 'B4', 'C#5'); pads(13, 'G#4', 'B4')
    s.melody(QUESTION[:2], 10, 0.62, 1, 'k')
    for bar, ch in [(10, CH_Q[0]), (11, CH_Q[1]), (12, CH_Q[2]), (13, CH_Q[3])]:
        s.p(ch[0], bar, 0, 4, 0.3); s.p(ch[1][1], bar, 1.5, 2.5, 0.26)
    for nt, bar, beat, d, v in [('C#5', 12, 1, 1, .42), ('B4', 12, 2, 1, .4), ('A4', 12, 3, 1.5, .4),
                                ('B4', 13, 0.5, 1, .4), ('G#4', 13, 1.5, 2.5, .38),
                                ('F#4', 14, 0, 1.5, .44), ('E4', 14, 1.5, 2, .38),
                                ('A4', 15, 1, 1, .42), ('B4', 15, 2, 2, .46)]:
        s.p(nt, bar, beat, d, v)
    s.p('G2', 14, 0, 4, 0.3); s.p('D3', 14, 1, 3, 0.25); s.p('A2', 15, 0, 4, 0.3); s.p('E3', 15, 1.5, 2.5, 0.25)
    s.k('F#5', 14, 2.5, 0.35); s.k('E5', 14, 3, 0.3); s.k('A5', 17, 3.25, 0.28)
    pads(16, 'F#4', 'A4', 0.75); pads(17, 'E4', 'C#5', 0.7)
    s.p('D2', 16, 0, 6, 0.27); s.p('A2', 16, 1, 5, 0.23); s.p('F#3', 16, 2.5, 4, 0.22)
    s.k('D5', 16, 1.5, 0.38); s.k('F#5', 16, 3, 0.32); s.k('E5', 17, 0.5, 0.34)
    s.p('A2', 17, 0, 4, 0.26); s.p('E3', 17, 1.5, 2.5, 0.22); s.p('B3', 17, 2.5, 1.5, 0.24)
    # A': the theme again, varied: ornaments, octave lift in the answer, kalimba echoes
    q2 = [[('F#4', 0, 1), ('G#4', 1, .5), ('A4', 1.5, .5), ('B4', 2, 2)],
          [('C#5', 0, .5), ('A4', .5, 1), ('F#4', 1.5, .5), ('E4', 2, 2)],
          QUESTION[2], [('G#4', 0, 1), ('F#4', 1, .5), ('E4', 1.5, 2.5)]]
    a2 = [[('F#5', 0, 1.5), ('A5', 1.5, .5), ('B5', 2, 2)],
          [('D5', 0, 1), ('E5', 1, 1), ('B4', 2, 1.5), ('A4', 3.5, .5)], ANSWER[2], ANSWER[3]]
    for i in range(4):
        s.left(CH_Q[i], 18 + i, 0.32); s.left(CH_A[i], 22 + i, 0.32)
        pads(18 + i, CH_Q[i][1][2], ['A4', 'F#4', 'B4', 'G#4'][i], 0.45)
        pads(22 + i, ['A4', 'B4', 'C#5', 'A4'][i], ['F#5', 'D5', 'E5', 'D5'][i], 0.5)
    s.melody(q2, 18, 0.54); s.melody(a2, 22, 0.5)
    for bar, notes in [(19, ['B5', 'A5']), (21, ['E5', 'B5']), (23, ['F#5', 'D5']), (25, ['A5', 'D6'])]:
        s.k(notes[0], bar, 2.5, 0.4); s.k(notes[1], bar, 3.25, 0.3)
    # outro: breathing space that leads back to the top
    pads(26, 'A4', 'F#5', 0.6); pads(27, 'B4', 'E5', 0.65)
    s.p('D2', 26, 0, 7, 0.26); s.p('A3', 26, 1.5, 5, 0.22); s.k('F#5', 26, 3, 0.3); s.k('E5', 27, 1, 0.26)
    return s.mix(0.0, -9)


def bloom_loop(rng):
    s = Score(rng, 24)
    chords = CH_Q + CH_A
    for rep in range(3):
        for i, (low, up) in enumerate(chords):
            bar = rep * 8 + i
            s.s(low[:-1] + str(int(low[-1]) + 1), bar, 0, 4, 0.75)
            for j, nt in enumerate(up[1:]):
                s.s(nt, bar, 0, 4, 0.55 - 0.08 * j)
            arp = [low, up[0], up[1], up[2], up[1][:-1] + str(int(up[1][-1]) + 1), up[2], up[1], up[0]]
            s.p(low, bar, 0, 3.8, 0.34)
            for e in range(1, 8):                          # flowing eighths, breathing on beat 4
                if rep == 0 and e in (3, 7):
                    continue
                s.p(arp[e], bar, e * 0.5, 1.6, 0.25 + 0.06 * np.sin(np.pi * e / 7))
            if rep == 2:
                s.g(up[2][:-1] + str(int(up[2][-1]) + 1), bar, 0, 4, 0.55, 0.3 if i % 2 else 0.7)
    s.melody(QUESTION, 0, 0.62, 1); s.melody(ANSWER, 4, 0.62, 1)
    s.melody(QUESTION, 8, 0.66, 0); s.melody(ANSWER, 12, 0.66, 0)
    s.melody(QUESTION, 8, 0.5, 1, 'k'); s.melody(ANSWER, 12, 0.5, 1, 'k')
    s.melody(QUESTION, 16, 0.68, 1); s.melody(ANSWER, 20, 0.64, 1)
    for bar in (17, 19, 21):
        s.k('A5', bar, 2.5, 0.4); s.k('E6', bar, 3.25, 0.25)
    return s.mix(0.0, -9)


def ending(rng):
    L = 13.6
    s = Score(rng, 0, circular=False, length=L)
    for low, up, bar in [(CH_A[1][0], CH_A[1][1], 0), (CH_A[2][0], CH_A[2][1], 1)]:
        s.left((low, up), bar, 0.36)
        for j, nt in enumerate(up):
            s.s(nt, bar, 0, 4, 0.55)
    s.melody([ANSWER[1], ANSWER[2]], 0, 0.58)
    for i, nt in enumerate(['D2', 'A2', 'F#3', 'D4', 'E4', 'A4', 'D5']):      # rolled Dadd9 home
        s.p(nt, 2, i * 0.22, 6, 0.42 if i in (0, 3, 6) else 0.3)
    for nt, v in [('D3', .7), ('A3', .55), ('F#4', .5), ('A4', .4)]:
        s.s(nt, 2, 0, 5.2, v)
    s.g('D5', 2, 0.5, 4.5, 0.6, 0.3); s.g('F#5', 2, 1.0, 4.0, 0.5, 0.7)
    s.k('F#5', 2, 2.5, 0.38); s.k('A5', 2, 3.25, 0.3); s.k('D6', 3, 0.5, 0.26)
    x = s.mix(0.0, -8)
    ramp_out(x[:, 0], 2.4); ramp_out(x[:, 1], 2.4)
    return x


SOUNDS = {'music_explore_loop': ('music', explore, -14), 'music_bloom_loop': ('music', bloom_loop, -13),
          'music_ending': ('music', ending, -10)}
