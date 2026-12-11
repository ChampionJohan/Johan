#!/usr/bin/env python3
"""EP1 5분(15초x20) 배경음악: make_adventure_music.py 의 120초 자작곡 구간(미스터리/코믹/추격/따뜻/살금/희망)을 장면 순서대로 재배열(크로스페이드).
사용: python3 -I tools/make_adventure_music_5min.py SRC120.wav OUT.wav"""
import sys, wave
import numpy as np
SR = 44100
w = wave.open(sys.argv[1]); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32000
seg = lambda s: x[int(s * SR):int((s + 15) * SR)]
# 클립별 원곡 시작초: 0 미스터리, 30 코믹, 45/60 추격, 75 따뜻, 90 살금, 105 희망
plan = [0,0,15,15,0,15, 90,30,45,60,90, 45,0,75,90,60,45, 30,105,105]
fade = int(1.0 * SR); out = np.zeros(int(300 * SR) + fade, np.float32)
for i, s in enumerate(plan):
    c = seg(s).copy(); c[:fade] *= np.linspace(0, 1, fade); c[-fade:] *= np.linspace(1, 0, fade)
    t = int(i * 15 * SR); out[t:t + len(c)] += c
out = out[:int(300 * SR)]; out[-int(3 * SR):] *= np.linspace(1, 0, int(3 * SR))
out /= max(1e-6, float(np.abs(out).max())) / 0.8
with wave.open(sys.argv[2], "wb") as o:
    o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR); o.writeframes((out * 32000).astype(np.int16).tobytes())
print("saved", sys.argv[2])
