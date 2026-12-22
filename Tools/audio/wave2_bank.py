# Packs sixteen slime effects from Pixabay (<UG_JELLY>, read only) into short grains the synthesiser can layer under its splats.
# Groups: 0 small impact, 1 medium, 2 massive, 3 jump, 4 liquify. Output is written by this lane only.
import glob, os, struct, subprocess, shutil
import numpy as np
SRC = (__import__('os').environ.get('UG_JELLY','_jelly')+'/Art/Audio/SFX/')
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')).replace('\\', '/')
SR = 48000
items = []
for g, (folder, longest) in enumerate((('SmallImpact', .45), ('MediumImpact', .7), ('MassiveImpact', 1.1), ('Jump', .6), ('Liquify', 1.6))):
    for f in sorted(glob.glob(SRC + folder + '/*.wav'))[:5]:
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
        x = np.frombuffer(raw, np.float32).astype(float)
        on = np.nonzero(np.abs(x) > np.abs(x).max() * .06)[0][0]          # start on the onset
        x = x[max(0, on - 96):][:int(longest * SR)]
        # keep the wet texture, drop rumble and hiss that would mask the synthesis
        X = np.fft.rfft(x, 1 << 17); fr = np.fft.rfftfreq(1 << 17, 1 / SR)
        X *= (fr ** 2 / (fr ** 2 + 90.0 ** 2)) * (1 / (1 + (fr / 11000.0) ** 6))
        x = np.fft.irfft(X)[:len(x)]
        x[:96] *= np.linspace(0, 1, 96); n = min(len(x), int(.12 * SR)); x[-n:] *= np.linspace(1, 0, n) ** 2
        x *= .7 / np.abs(x).max()
        items.append((g, (x * 32767).astype('<i2')))
        print(g, os.path.basename(f), '%.2fs' % (len(x) / SR))
out = ROOT + '/Art/Export/audio/wave2_bank.bin'
with open(out, 'wb') as fh:
    fh.write(b'UGWB' + struct.pack('<I', len(items)))
    for g, x in items: fh.write(struct.pack('<II', g, len(x)))
    for g, x in items: fh.write(x.tobytes())
shutil.copyfile(out, ROOT + '/Content/Audio/wave2_bank.bin')
print('wrote', out, os.path.getsize(out))
