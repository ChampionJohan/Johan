#!/usr/bin/env python3
"""Canva 가 입모양과 함께 만든 영어 대사(원음 유지) 클립 c01~cNN 을 이어 붙이고
영어 자막(말하는 구간에 맞춤) + 자작 음악(작게)을 얹는다.
  python3 -I tools/make_native_ep.py longform/mini/ep1n lines.json [--music music.wav] [--out NAME.mp4]
lines.json: [{clip:1, a:6.5, b:9.8, text:"..."}]  a,b = 그 컷의 대사 구간(초). 안에서 실제 소리가 난 구간으로 좁힌다."""
import sys, os, json, glob, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from short_engine import FONT
folder, lj = sys.argv[1], sys.argv[2]
arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
clips = sorted(glob.glob(f"{folder}/c[0-9][0-9].mp4"))
dur = [float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", c])) for c in clips]
off = np.concatenate([[0], np.cumsum(dur)])
def speech(ci, a, b):
    p = f"/tmp/_v{ci}.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", clips[ci - 1], "-vn", "-ac", "1", "-ar", "16000", p], check=True)
    w = wave.open(p); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float); n = 1600
    ts = [i / 10 for i in range((len(x) - n) // n) if a <= i / 10 < b and np.sqrt((x[i * n:(i + 1) * n] ** 2).mean()) > 700]
    return (max(a, ts[0] - 0.1), min(b, ts[-1] + 0.5)) if ts else (a, b)
subs = []
for l in json.load(open(lj)):
    s, e = speech(l["clip"], l["a"], l["b"]); o = off[l["clip"] - 1]
    subs.append((o + s, o + e + 0.2, l["text"])); print(l["clip"], round(s, 1), round(e, 1), l["text"])
W, H = 1920, 1080; fe = ImageFont.truetype(FONT, 58); ovl = []
for i, (a, b, t) in enumerate(subs):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    bw = d.textlength(t, font=fe) + 90; x0 = (W - bw) / 2; y0 = H - 170
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + 105], 40, fill=(255, 255, 255, 225), outline=(30, 40, 90, 255), width=5)
    d.text((W / 2, y0 + 53), t, font=fe, fill=(30, 40, 90, 255), anchor="mm")
    p = f"{folder}/sub{i:02d}.png"; im.save(p); ovl.append((p, a, b))
NC = len(clips); music = arg("--music")
inputs = sum([["-i", c] for c in clips], []) + (["-i", music] if music else []) + sum([["-i", p] for p, _, _ in ovl], [])
fc = "".join(f"[{i}:v]scale=1920:1080:flags=lanczos,setsar=1,fps=24[v{i}];[{i}:a]aresample=44100,aformat=channel_layouts=stereo[a{i}];" for i in range(NC))
fc += "".join(f"[v{i}][a{i}]" for i in range(NC)) + f"concat=n={NC}:v=1:a=1[vc][ac];"
k = NC
if music:
    fc += f"[{k}:a]aresample=44100,aformat=channel_layouts=stereo,volume=0.3[mu];[ac][mu]amix=inputs=2:duration=first:normalize=0[aout];"; k += 1
else:
    fc += "[ac]anull[aout];"
last = "vc"
for j, (p, a, b) in enumerate(ovl):
    fc += f"[{last}][{k + j}:v]overlay=0:0:enable='between(t,{a:.2f},{b:.2f})'[o{j}];"; last = f"o{j}"
out = f"{folder}/{arg('--out', 'EP_native.mp4')}"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", fc.rstrip(";"), "-map", f"[{last}]", "-map", "[aout]",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-b:a", "160k", "-shortest", out], check=True)
print(out)
