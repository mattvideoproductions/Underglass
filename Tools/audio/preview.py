"""Spectrogram sheets per category plus measurements. No playback anywhere."""
import json
import numpy as np
from scipy.io import wavfile
from scipy import signal
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

A = (__import__('os').environ.get('UG_ROOT','.')+'/Art/Export/audio/')
P = (__import__('os').environ.get('UG_ROOT','.')+'/Art/Preview/audio/')
M = json.load(open(A + 'manifest.json'))
BANDS = [(40, 150), (150, 600), (600, 2500), (2500, 9000)]


def load(n):
    r, x = wavfile.read(A + n + '.wav')
    x = x.astype(float) / 32768
    return x if x.ndim == 1 else x.mean(1)


def shares(x, r=48000):
    f = np.fft.rfftfreq(len(x), 1 / r)
    p = np.abs(np.fft.rfft(x)) ** 2
    e = np.array([p[(f >= a) & (f < b)].sum() for a, b in BANDS])
    return 100 * e / e.sum(), 100 * e[1 - 1:].sum() / p.sum()


def tail_ms(x, r=48000, band=None, floor=-40):
    """Time from the envelope peak to the last moment it is above `floor` dB."""
    if band:
        x = signal.sosfilt(signal.butter(4, band, 'bandpass', fs=r, output='sos'), x)
    k = int(.005 * r)
    e = np.sqrt(np.convolve(x ** 2, np.ones(k) / k, 'same'))
    above = np.nonzero(e > e.max() * 10 ** (floor / 20))[0]
    return (above[-1] - e.argmax()) / r * 1000


os_rows = []
for m in M:
    if m['category'] in ('jelly', 'dew') or m['name'] in ('water_run_loop', 'fountain_burst', 'valve_open'):
        x = load(m['name'])
        s, _ = shares(x)
        body = signal.sosfilt(signal.butter(4, [80, 300], 'bandpass', fs=48000, output='sos'), x)
        os_rows.append('%-20s %7.1f %8.1f %9.1f %10.1f %9.1f %8.0f' % (
            m['name'], *s, 100 * np.sum(body ** 2) / np.sum(x ** 2),
            len(x) / 48 if m['loop'] else tail_ms(x)))
head = '%-20s %7s %8s %9s %10s %9s %8s' % ('wet sound', '40-150', '150-600', '600-2500', '2500-9000', '80-300 %', 'tail ms')
open(P + 'band_energy.txt', 'w').write(head + '\n' + '\n'.join(os_rows) + '\n')

for cat in sorted({m['category'] for m in M}):
    ms = [m for m in M if m['category'] == cat]
    cols = 1 if cat in ('music', 'ambience') else 3
    rows = int(np.ceil(len(ms) / cols))
    fig, axs = plt.subplots(rows, cols, figsize=(12.8, rows * (2.8 if cols == 1 else 1.9) + 0.3), dpi=100, squeeze=False)
    for ax in axs.flat:
        ax.axis('off')
    for ax, m in zip(axs.flat, ms):
        ax.axis('on')
        x = load(m['name'])
        nper = 4096 if cat in ('music', 'ambience') else 1024
        hop = max(nper // 8, len(x) // 1400)
        f, t, S = signal.spectrogram(x, 48000, 'hann', nper, max(0, nper - hop), mode='magnitude')
        S = 20 * np.log10(S + 1e-9)
        ax.pcolormesh(t, f, S, vmin=S.max() - 75, vmax=S.max(), shading='auto', cmap='magma', rasterized=True)
        ax.set_yscale('log')
        ax.set_ylim(40, 16000 if cat != 'music' else 6000)
        ax.set_title('%s  %.2fs' % (m['name'], len(x) / 48000), fontsize=8)
        ax.tick_params(labelsize=6)
    fig.tight_layout()
    fig.savefig(P + cat + '.png')
    plt.close(fig)
print('\n'.join([head] + os_rows))
