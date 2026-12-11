#!/usr/bin/env python3
"""대화형 미니 에피소드 조립: Canva 클립(c01~c06) + 캐릭터 영어 대사(Kokoro) + 한/영 자막. 합성 음악·효과음 없음.
사용: python3 -I tools/make_mini_dub.py longform/mini/ep1d [--native 0.0]"""
import os, subprocess, sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import short_engine as se
from short_engine import Mix, FONT
from story_engine import PROFILES, TAG

folder = sys.argv[1]
native = float(sys.argv[sys.argv.index("--native") + 1]) if "--native" in sys.argv else 0.0
LINES = json.load(open(f"{folder}/dialogue.json"))   # [{clip, t, who, text, ko}]
CLIP = 15.0
m = Mix(); m.a = np.zeros(int(se.SR * (CLIP * 6 + 2)), np.float32)
subs = []
for l in LINES:
    t0 = (l["clip"] - 1) * CLIP + l["t"]
    who = l["who"].split("+")
    d = 0
    for w in who:
        v, sp, pitch = PROFILES[w]
        d = max(d, m.voice(t0, l["text"], voice=v, speed=sp, kid=pitch))
    subs.append((t0, t0 + d + 0.3, l["who"], l["text"], l["ko"]))
    print(f'clip{l["clip"]} {l["t"]:.1f}s {l["who"]}: {d:.2f}s', "  (끝 %.1f)" % (l["t"] + d))
m.a = m.a[: int(se.SR * CLIP * 6)]
dub = f"{folder}/dub.wav"; m.save(dub)
# 자막 PNG
W, H = 1920, 1080
fe = ImageFont.truetype(FONT, 54); fk = ImageFont.truetype(FONT, 40)
ovl = []
for i, (a, b, who, en, ko) in enumerate(subs):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    tw = max(d.textlength(en, font=fe), d.textlength(ko, font=fk)); bw = tw + 90
    x0 = (W - bw) / 2; y0 = H - 205
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + 150], 40, fill=(255, 255, 255, 225), outline=(30, 40, 90, 255), width=5)
    d.text((W / 2, y0 + 50), en, font=fe, fill=(30, 40, 90, 255), anchor="mm")
    d.text((W / 2, y0 + 108), ko, font=fk, fill=(90, 100, 140, 255), anchor="mm")
    p = f"{folder}/sub{i:02d}.png"; im.save(p); ovl.append((p, a, b))
inputs = []
for i in range(1, 7): inputs += ["-i", f"{folder}/c{i:02d}.mp4"]
inputs += ["-i", dub] + sum([["-i", p] for p, _, _ in ovl], [])
fc = "".join(f"[{i}:v]scale=1920:1080:flags=lanczos,setsar=1,fps=24[v{i}];" for i in range(6))
fc += "".join(f"[v{i}]" for i in range(6)) + "concat=n=6:v=1:a=0[vc];"
last = "vc"
for j, (p, a, b) in enumerate(ovl):
    fc += f"[{last}][{7 + j}:v]overlay=0:0:enable='between(t,{a:.2f},{b:.2f})'[o{j}];"; last = f"o{j}"
if native > 0:
    fc += "".join(f"[{i}:a]aresample=44100,volume={native}[a{i}];" for i in range(6))
    fc += "".join(f"[a{i}]" for i in range(6)) + "concat=n=6:v=0:a=1[an];[6:a]aresample=44100[dv];[an][dv]amix=inputs=2:duration=longest:normalize=0[aout]"
else:
    fc += "[6:a]aresample=44100[aout]"
out = f"{folder}/EP1_dialogue{'_ambient' if native > 0 else ''}.mp4"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", fc, "-map", f"[{last}]", "-map", "[aout]",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-b:a", "160k", "-shortest", out], check=True)
print(out)
