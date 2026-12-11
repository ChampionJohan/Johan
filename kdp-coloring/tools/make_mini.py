#!/usr/bin/env python3
"""90초 미니 에피소드: 클립 6개 -> 1920x1080 mp4. 자작 음악(오르골+피치카토)을 장면 분위기에 맞춰 깐다.
사용: python3 tools/make_mini.py longform/mini/ep1 OUT.mp4"""
import subprocess, sys, os, wave
import numpy as np
folder, out = sys.argv[1], sys.argv[2]
names = [f"c0{i}" for i in range(1, 7)]
clips = [f"{folder}/{n}.mp4" for n in names]
XF = 0.4
durs = [float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",c])) for c in clips]
starts = [sum(durs[:i]) - i*XF for i in range(6)]
total = starts[-1] + durs[-1]
SR = 44100
# ---- music ----
def hz(m): return 440*2**((m-69)/12)
def tone(buf, t0, dur, m, amp, kind):
    i0 = int(t0*SR); n = int(dur*SR)
    if i0 >= len(buf): return
    n = min(n, len(buf)-i0); t = np.arange(n)/SR; f = hz(m)
    if kind == "box":   # music box: bell partials, fast decay
        w = np.sin(2*np.pi*f*t)+.4*np.sin(2*np.pi*f*2.76*t)*np.exp(-t*9)+.2*np.sin(2*np.pi*f*5.4*t)*np.exp(-t*14)
        e = np.exp(-t*3.2)
    elif kind == "pluck":
        w = np.sin(2*np.pi*f*t)+.3*np.sin(4*np.pi*f*t); e = np.exp(-t*9)
    else:               # soft pad
        w = np.sin(2*np.pi*f*t)+.3*np.sin(2*np.pi*f*2*t); e = np.minimum(1, t*4)*np.exp(-t*1.2)
    buf[i0:i0+n] += amp*w*e
mus = np.zeros(int((total+1)*SR))
C = [60,62,64,67,69,72]   # C major pentatonic
# sec 0-15 gentle waltz (clip1)
rng = np.random.default_rng(7)
def section(t0, t1, bpm, kind, amp, pat):
    b = 60/bpm; t = t0; k = 0
    while t < t1:
        tone(mus, t, 1.4 if kind=="box" else .4, pat[k % len(pat)], amp, kind); t += b/2; k += 1
section(0, starts[1]+XF, 84, "box", .16, [72,67,64,67,69,64,67,62])
# chase: bouncy pizzicato
section(starts[1], starts[3]+durs[3]-3, 132, "pluck", .17, [60,64,67,64,62,65,69,65,60,67,64,72])
# bass hits on beats during chase
t = starts[1]
while t < starts[3]+durs[3]-3:
    tone(mus, t, .3, 48 if int(t/.4545)%2==0 else 55, .22, "pluck"); t += .4545
# quiet nest (clip4): sparse low pad
for tt, m in [(starts[3], 57), (starts[3]+5, 53), (starts[3]+10, 55)]:
    tone(mus, tt, 5, m, .12, "pad"); tone(mus, tt, 5, m+7, .08, "pad")
# warm heart (clip5-6): music box lullaby + pads
section(starts[4], total-2, 72, "box", .2, [64,67,72,71,69,67,64,67,69,67,64,62,60,64,67,72])
for tt, ch in [(starts[4],[48,60,64]),(starts[4]+5,[53,60,65]),(starts[4]+10,[55,59,62]),(starts[5],[48,60,64]),(starts[5]+5,[53,60,65]),(starts[5]+10,[48,64,67,72])]:
    for m in ch: tone(mus, tt, 5.2, m, .08, "pad")
mus *= np.clip(np.minimum(np.arange(len(mus))/(SR*1.0), (len(mus)-np.arange(len(mus)))/(SR*3.0)), 0, 1)
mus = mus/np.max(np.abs(mus))*.5
wavp = os.path.join(os.path.dirname(os.path.abspath(out)) or ".", "mini_music.wav")
with wave.open(wavp, "w") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mus*32767).astype("<i2").tobytes())
# ---- video ----
inp = sum([["-i", c] for c in clips], []) + ["-i", wavp]
fc = []
for i in range(6):
    fc.append(f"[{i}:v]scale=1920:1080:flags=lanczos,fps=24,setsar=1[v{i}]")
prev = "v0"; off = 0
for i in range(1, 6):
    off = starts[i]
    fc.append(f"[{prev}][v{i}]xfade=transition=fade:duration={XF}:offset={off:.3f}[x{i}]"); prev = f"x{i}"
a = "0:a"
fc.append(f"[0:a]aresample=44100[a0]")
pa = "a0"
for i in range(1, 6):
    fc.append(f"[{i}:a]aresample=44100[a{i}]"); fc.append(f"[{pa}][a{i}]acrossfade=d={XF}[ac{i}]"); pa = f"ac{i}"
fc.append(f"[{pa}]volume=.8[amb]; [6:a]volume=1.0[m]; [amb][m]amix=inputs=2:duration=first:normalize=0[aout]")
subprocess.check_call(["ffmpeg","-v","error","-y",*inp,"-filter_complex",";".join(fc),"-map",f"[{prev}]","-map","[aout]","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k",out])
print("ok", round(total,1))
