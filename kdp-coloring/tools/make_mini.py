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
C = [60,62,64,67,69,72]
rng = np.random.default_rng(7)
def section(t0, t1, bpm, kind, amp, pat):
    b = 60/bpm; t = t0; k = 0
    while t < t1:
        tone(mus, t, 1.4 if kind=="box" else .4, pat[k % len(pat)], amp, kind); t += b/2; k += 1
# sec 0-30 (clips 1-2) playful box
section(0, starts[2]+XF, 96, "box", .15, [72,67,64,67,69,64,67,62])
# clip 3 chase: bouncy pizzicato + bass
section(starts[2], starts[3]+XF, 138, "pluck", .17, [60,64,67,64,62,65,69,65,60,67,64,72])
t = starts[2]
while t < starts[3]:
    tone(mus, t, .3, 48 if int(t/.4348)%2==0 else 55, .22, "pluck"); t += .4348
# clip 4: tense then hush (only a soft pad in the last 5s)
for tt, m in [(starts[3], 52), (starts[3]+5, 50)]:
    tone(mus, tt, 5, m, .10, "pad")
# clip 5: hopeful swelling
section(starts[4], starts[5]+XF, 84, "box", .17, [64,67,72,71,69,67,64,67,69,72,76,72])
for tt, ch in [(starts[4],[48,60,64]),(starts[4]+5,[53,60,65]),(starts[4]+10,[55,59,62,67])]:
    for m in ch: tone(mus, tt, 5.2, m, .09, "pad")
# clip 6: warm lullaby
section(starts[5], total-2, 66, "box", .2, [72,71,69,67,64,67,69,67,64,62,60,64,67,72,71,72])
for tt, ch in [(starts[5],[48,60,64]),(starts[5]+5,[53,60,65]),(starts[5]+10,[48,64,67,72])]:
    for m in ch: tone(mus, tt, 5.4, m, .09, "pad")
# SFX
def noise_burst(t0, dur, f, amp):
    i0 = int(t0*SR); n = int(dur*SR); t = np.arange(n)/SR
    x = rng.standard_normal(n); x = np.convolve(x, np.ones(int(SR/f))/int(SR/f), mode="same")
    mus[i0:i0+n] += amp*x*np.sin(np.pi*t/dur)
for tt in (0.3, 1.6, starts[0]+10.3, starts[0]+12.3): noise_burst(tt, .9, 120, 1.2)   # tummy rumbles
for k in range(5): tone(mus, starts[1]+3.0+k*.35, .5, 84+k%2*3, .25, "pluck")         # coins
tone(mus, starts[1]+12.0, .4, 36, .5, "pluck")                                        # pretzel thunk
for k in range(4): tone(mus, starts[4]+13.2+k*.12, 1.2, 84+k*3, .22, "box")            # grab chime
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
fc.append(f"[{pa}]volume=0[amb]; [6:a]volume=1.0[m]; [amb][m]amix=inputs=2:duration=longest:normalize=0[aout]")
subprocess.check_call(["ffmpeg","-v","error","-y",*inp,"-filter_complex",";".join(fc),"-map",f"[{prev}]","-map","[aout]","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k",out])
print("ok", round(total,1))
