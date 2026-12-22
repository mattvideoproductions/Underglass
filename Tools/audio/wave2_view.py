# Spectrogram and waveform pictures: python wave2_view.py out.png a.wav [b.wav ...]
import sys, numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.io import wavfile
files = sys.argv[2:]
fig, ax = plt.subplots(len(files) * 2, 1, figsize=(15, 4.2 * len(files)), gridspec_kw={'height_ratios': [1, 3] * len(files)}, squeeze=False)
for i, f in enumerate(files):
    r, x = wavfile.read(f); x = x.astype(float) / (32768 if x.dtype == np.int16 else 1); m = x.mean(1) if x.ndim > 1 else x
    t = np.arange(len(m)) / r
    ax[2 * i, 0].plot(t, m, lw=.3); ax[2 * i, 0].set_xlim(0, t[-1]); ax[2 * i, 0].set_title('%s  peak %.2f' % (f.split('/')[-1], np.abs(x).max()))
    ax[2 * i + 1, 0].specgram(m + 1e-9, NFFT=1024, Fs=r, noverlap=768, cmap='magma', vmin=-120, vmax=-30)
    ax[2 * i + 1, 0].set_ylim(30, 18000); ax[2 * i + 1, 0].set_yscale('symlog', linthresh=500)
plt.tight_layout(); plt.savefig(sys.argv[1], dpi=100)
