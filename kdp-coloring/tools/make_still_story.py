#!/usr/bin/env python3
"""같은 그림체 정지 그림 N장 -> 세로 쇼츠 base.mp4 (켄번스 + 크로스페이드 + 음악·효과음).
사용: python3 tools/make_still_story.py <폴더> <out.mp4> <장당초 쉼표목록>   (폴더/s1.png ... sN.png)
이후 tools/ai_compose.py 로 마지막 'I am <이름>!' 를 입힌다."""
import os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from short_engine import W, H, FPS, Mix
from PIL import Image

folder, out, durs = sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3].split(",")]
n = len(durs)
XF = 0.7
imgs = [Image.open(os.path.join(folder, f"s{i+1}.png")).convert("RGB").resize((W, H)) for i in range(n)]
starts = [sum(durs[:i]) - i * XF for i in range(n)]
total = starts[-1] + durs[-1]
# (확대 시작, 끝, 가로 이동 방향)
MOVES = [(1.00, 1.08, 0.0), (1.08, 1.00, 0.0), (1.00, 1.10, 0.0), (1.00, 1.08, 0.0), (1.00, 1.07, 0.0)]


def kb(i, t):
    z0, z1, _ = MOVES[i % len(MOVES)]
    u = min(max(t / durs[i], 0.0), 1.0)
    z = z0 + (z1 - z0) * u
    cw, ch = W / z, H / z
    x, y = (W - cw) / 2, (H - ch) * 0.55
    return imgs[i].resize((W, H), Image.BILINEAR, box=(x, y, x + cw, y + ch))


m = Mix()
m.music(total, g=0.16, mood="adventure")
for i in range(1, n):
    m.whoosh(starts[i] - 0.1, d=0.8, g=0.25)
m.sparkle(starts[2] + 1.2)
m.sparkle(starts[3] + 0.3, notes=(784, 1047, 1319, 1568), gap=0.15)
wav = out + ".wav"
m.save(wav)
wr = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                       "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-shortest", out], stdin=subprocess.PIPE)
for f in range(int(total * FPS)):
    t = f / FPS
    idx = max(i for i in range(n) if starts[i] <= t)
    fr = kb(idx, t - starts[idx])
    if idx > 0 and t - starts[idx] < XF:
        prev = kb(idx - 1, t - starts[idx - 1])
        fr = Image.blend(prev, fr, (t - starts[idx]) / XF)
    wr.stdin.write(fr.tobytes())
wr.stdin.close(); wr.wait(); os.remove(wav)
print("saved", out, round(total, 2), "s")
