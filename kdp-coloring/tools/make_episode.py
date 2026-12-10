#!/usr/bin/env python3
"""미국편 에피소드: 15초 클립 12개 -> 가로 1920x1080 한 편. 자작 주제곡을 장면에 맞춰 편곡해 깔고 최소 대사만 넣는다.
사용: python3 tools/make_episode.py longform/usa/ep OUT.mp4"""
import os, subprocess, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import kapi_theme as kt
from short_engine import Mix, SR

folder, out = sys.argv[1], sys.argv[2]
clips = [os.path.join(folder, "c%02d.mp4" % i) for i in range(1, 13)]
XF = 0.4
durs = [float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", c])) for c in clips]
starts = [sum(durs[:i]) - i * XF for i in range(12)]
total = starts[-1] + durs[-1]
print("total", round(total, 1))

# 1) 영상: xfade 체인 + 오디오 acrossfade 체인
inp = []
for c in clips:
    inp += ["-i", c]
fc = []
for i in range(12):
    fc.append(f"[{i}:v]scale=1920:1080:flags=lanczos,fps=24,setsar=1,format=yuv420p[v{i}]")
    fc.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo[a{i}]")
cur = "v0"; acur = "a0"
for i in range(1, 12):
    off = starts[i]
    fc.append(f"[{cur}][v{i}]xfade=transition=fade:duration={XF}:offset={off:.3f}[x{i}]"); cur = f"x{i}"
    fc.append(f"[{acur}][a{i}]acrossfade=d={XF}:c1=tri:c2=tri[b{i}]"); acur = f"b{i}"
tmp = out + ".v.mp4"
subprocess.check_call(["ffmpeg", "-y", "-v", "error", *inp, "-filter_complex", ";".join(fc), "-map", f"[{cur}]", "-map", f"[{acur}]",
                       "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", tmp])

# 2) 음악: 주제곡 조각 + 감정 장면용 잔잔한 곡
theme = kt.render("/tmp/_theme.wav") if not os.path.exists("/tmp/_theme.wav") else None
with wave.open("/tmp/_theme.wav") as w:
    th = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 30000
BAR = kt.BAR


def sl(b0, b1):
    return th[int(b0 * BAR * SR): int(b1 * BAR * SR)]


def soft(dur, mood, g):
    m = Mix(); m.a = np.zeros(int(dur * SR) + SR, np.float32); m.music(dur=dur, g=g, mood=mood)
    return m.a[: int(dur * SR)]


def fit(x, dur):
    n = int(dur * SR)
    x = x[:n] if len(x) >= n else np.pad(x, (0, n - len(x)))
    f = int(0.5 * SR)
    x = x.copy(); x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
    return x


def seg_time(i0, i1):          # 클립 i0부터 i1 직전까지의 길이(초)
    return starts[i1] - starts[i0] if i1 < 12 else total - starts[i0]


music = np.zeros(int((total + 2) * SR), np.float32)


def put(t0, x, g=1.0):
    i = int(t0 * SR); music[i:i + len(x)] += x[: len(music) - i] * g


put(starts[0], fit(sl(0, 12), starts[2] - starts[0] + 8))                 # 인트로+벌스 (클립 1-2)
put(starts[2] + 8, fit(sl(12, 20), 15.5))                                  # 후렴
put(starts[3] + 8.5, fit(sl(20, 24), 7.7))                                 # 브리지 (경기장 전)
put(starts[3] + 16, fit(sl(24, 32), starts[5] - starts[3] - 16 + 1))       # 마지막 후렴 (경기장~촬영장)
put(starts[5], fit(soft(seg_time(5, 6), "lullaby", 0.45), seg_time(5, 6)))     # 협곡: 잔잔
put(starts[6], fit(sl(12, 20), seg_time(6, 7) + 1))                         # 간헐천: 후렴으로 스펙터클
put(starts[7], fit(soft(seg_time(7, 8), "dreamy", 0.4), seg_time(7, 8)))       # 안개
put(starts[8], fit(soft(seg_time(8, 10), "lullaby", 0.5), seg_time(8, 10)))    # 둥지 발견~선물
put(starts[10], fit(sl(24, 34), seg_time(10, 11) + 2))                      # 로켓: 주제곡 피날레
put(starts[11], fit(soft(seg_time(11, 12), "happy", 0.4), seg_time(11, 12)))   # 엔딩 해변
# 3) 최소 대사 (화면에 보이는 인물만)
m = Mix(); m.a = np.zeros(int((total + 2) * SR), np.float32)
LINES = [(starts[0] + 10.0, "My star!", "Panny"), (starts[0] + 13.4, "Follow that bird!", "Kapi"),
         (starts[3] + 13.6, "Touchdown?", "Kapi"), (starts[5] + 11.6, "Thank you, Kapi.", "Kimmy"),
         (starts[9] + 3.2, "It's yours.", "Panny"), (starts[10] + 11.0, "Thank you!", "Panny"),
         (starts[11] + 2.0, "Friends are the best.", "Kapi")]
for t0, text, who in LINES:
    v, sp, pt = {"Kapi": ("am_liam", 1.0, 1.0), "Panny": ("af_heart", 1.08, 1.10), "Kimmy": ("af_sky", 1.0, 1.07)}[who]
    m.voice(t0, text, voice=v, speed=sp, kid=pt)
voice = m.a[: len(music)]

mx = music * 0.55
mx_len = min(len(mx), len(voice))
bed = mx[:mx_len] + voice[:mx_len] * 1.4
bed = np.tanh(bed * 1.2) / np.tanh(1.2)
wav = out + ".bed.wav"
with wave.open(wav, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((bed / max(1, np.abs(bed).max() / 0.9) * 30000).astype(np.int16).tobytes())
subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-i", wav, "-filter_complex",
                       "[0:a]volume=0.9[a0];[1:a]aformat=channel_layouts=stereo[a1];[a0][a1]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]",
                       "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", out])
os.remove(tmp); os.remove(wav)
print("saved", out)
