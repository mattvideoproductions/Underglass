# Turns a recorded bot take plus its sound log into one mp4 for the owner, through the game's own synthesiser.
#   python Tools/audio/wave2_video.py [script name, default sound_video]
# The HUD's ambience and music loops are not part of the synthesiser, so they are laid under it here at the game's volumes.
import os, re, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')).replace('\\', '/')
name = sys.argv[1] if len(sys.argv) > 1 else 'sound_video'
D = ROOT + '/Saved/UG/' + name + '/'
A = ROOT + '/Art/Export/audio/'
EXE = ROOT + '/Tools/voice_render/out/voice_render.exe'
wav, mp4 = D + 'sound.wav', D + name + '_with_sound.mp4'


def render(gain):   # 1.0 = the game's own mix level
    # HUD: ambience .16, music .20 on files imported at unit gain
    r = subprocess.run([EXE, D + 'sound.log', wav, '--bank', A + 'wave2_bank.bin', '--float', 
                        '--bed', A + 'amb_glasshouse_loop.wav', str(.16), '--bed', A + 'music_explore_loop.wav', str(.10)],
                       capture_output=True, text=True, check=True)
    print(r.stdout.strip())


def loud(f):
    e = subprocess.run(['ffmpeg', '-hide_banner', '-i', f, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    s = e[e.rindex('Summary:'):]
    return float(re.search(r'I:\s+(-?[\d.]+)', s).group(1)), float(re.search(r'Peak:\s+(-?[\d.]+)', s).group(1))


render(1.0)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', D + 'take.mp4', '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-shortest', mp4], check=True)
print(mp4)
e = subprocess.run(['ffmpeg', '-hide_banner', '-i', mp4, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
m = sorted(float(v) for v in re.findall(r' M:\s*(-?[\d.]+)', e) if float(v) > -70)
print('mix: %.1f LUFS integrated, peak %.1f dBFS; momentary 10th %.1f, 95th %.1f, loudest %.1f LUFS' % (*loud(mp4), m[len(m) // 10], m[len(m) * 95 // 100], m[-1]))
