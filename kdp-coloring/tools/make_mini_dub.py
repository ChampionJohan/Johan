#!/usr/bin/env python3
"""대화형 미니 에피소드 조립: Canva 클립(c01~cNN) + 캐릭터 영어 대사(Kokoro) + 영어 자막 + (선택) 자작 음악.
Canva 원본 소리는 항상 제거(중국어 등 이상한 음성이 섞임). 사용:
  python3 -I tools/make_mini_dub.py longform/mini/ep1s [--music music.wav] [--out NAME.mp4]
폴더에 dialogue.json: [{clip, t, who("A" 또는 "A+B"), text}] 필요."""
import os, subprocess, sys, json, glob, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import short_engine as se
from short_engine import Mix, FONT
from story_engine import PROFILES

PROFILES = dict(PROFILES)
PROFILES.update({"Rocco": ("bm_lewis", 1.08, 1.18), "Bruno": ("am_onyx", 0.95, 0.86)})   # (음색, 속도, 음높이)

folder = sys.argv[1]
arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
music = arg("--music")
clips = sorted(glob.glob(f"{folder}/c[0-9][0-9].mp4"))
NC = len(clips); CLIP = 15.0; TOTAL = NC * CLIP
LINES = json.load(open(f"{folder}/dialogue.json"))
m = Mix(); m.a = np.zeros(int(se.SR * (TOTAL + 2)), np.float32)
subs = []
for l in LINES:
    t0 = (l["clip"] - 1) * CLIP + l["t"]
    d = 0
    for w in l["who"].split("+"):
        v, sp, pitch = PROFILES[w]
        if l.get("dur"):                                   # 입 움직이는 구간(dur초)에 맞춰 말 속도 조절(음높이 유지)
            probe = Mix(); probe.a = np.zeros(int(se.SR * 30), np.float32); probe.kokoro = m.kokoro
            d0 = probe.voice(0, l["text"], voice=v, speed=sp, kid=pitch)
            sp = sp * min(1.35, max(0.75, d0 / l["dur"]))
        d = max(d, m.voice(t0, l["text"], voice=v, speed=sp, kid=pitch))
    subs.append((t0, t0 + d + 0.3, l["text"]))
    print(f'clip{l["clip"]} {l["t"]:.1f}s {l["who"]}: {d:.2f}s (끝 {l["t"] + d:.1f}s)')
m.a = m.a[: int(se.SR * TOTAL)]
voice = m.a.copy()
peak = float(np.abs(voice).max()) or 1.0
final = voice / peak * 0.9
if music:                                                    # 대사 구간에서 음악을 줄이는(더킹) 믹스
    with wave.open(music) as w:
        mu = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    mu = np.resize(mu, len(final))
    env = np.convolve(np.abs(voice / peak), np.ones(int(0.25 * se.SR)) / int(0.25 * se.SR), "same")
    env = np.minimum(1, env * 6)
    gain = 0.55 - 0.33 * env                                 # 말할 때 0.22, 평소 0.55
    final = final + mu * gain
    final /= max(1.0, float(np.abs(final).max()) / 0.92)
dub = f"{folder}/dub.wav"
with wave.open(dub, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(se.SR)
    w.writeframes((final * 32000).astype(np.int16).tobytes())
# 영어 자막 PNG
W, H = 1920, 1080
fe = ImageFont.truetype(FONT, 56)
ovl = []
for i, (a, b, en) in enumerate(subs):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    bw = d.textlength(en, font=fe) + 90; x0 = (W - bw) / 2; y0 = H - 170
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + 105], 40, fill=(255, 255, 255, 225), outline=(30, 40, 90, 255), width=5)
    d.text((W / 2, y0 + 53), en, font=fe, fill=(30, 40, 90, 255), anchor="mm")
    p = f"{folder}/sub{i:02d}.png"; im.save(p); ovl.append((p, a, b))
inputs = sum([["-i", c] for c in clips], []) + ["-i", dub] + sum([["-i", p] for p, _, _ in ovl], [])
fc = "".join(f"[{i}:v]scale=1920:1080:flags=lanczos,setsar=1,fps=24[v{i}];" for i in range(NC))
fc += "".join(f"[v{i}]" for i in range(NC)) + f"concat=n={NC}:v=1:a=0[vc];"
last = "vc"
for j, (p, a, b) in enumerate(ovl):
    fc += f"[{last}][{NC + 1 + j}:v]overlay=0:0:enable='between(t,{a:.2f},{b:.2f})'[o{j}];"; last = f"o{j}"
fc += f"[{NC}:a]aresample=44100[aout]"
out = f"{folder}/{arg('--out', 'EP_dialogue.mp4')}"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", fc, "-map", f"[{last}]", "-map", "[aout]",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-b:a", "160k", "-shortest", out], check=True)
print(out)
