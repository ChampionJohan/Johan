#!/usr/bin/env python3
"""AI 영상(Canva) 위에 템플릿 스타일 글자·목소리를 입히는 도구.
사용: python3 tools/ai_compose.py <config.json>
config: {"base":"x.mp4","out":"y.mp4","title":["Kapi is","Born!"],"badge":"Origin · Ep.0","title_t":[0.3,3.4],
 "lines":[{"t":[0.4,3.4],"text":["Everyone loves","a capybara."],"say":"Everyone loves a capybara.","voice":"af_heart","color":[255,217,61]}],
 "subscribe_t":27.0, "music_gain":0.5}"""
import json, os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from short_engine import W, H, FPS, FONT, NAVY, YELLOW, Mix, caption, ease
from PIL import Image, ImageDraw, ImageFont


def pill(im, text, y, fill, fg=(255, 255, 255), size=56):
    d = ImageDraw.Draw(im, "RGBA")
    f = ImageFont.truetype(FONT, size)
    w = d.textlength(text, font=f) + 80
    d.rounded_rectangle([W / 2 - w / 2, y - 55, W / 2 + w / 2, y + 55], 55, fill=fill)
    d.text((W // 2, y), text, font=f, fill=fg, anchor="mm")


def title(im, lines, t, t0, t1, y=330):
    if not (t0 <= t < t1):
        return
    u = ease(min(1, (t - t0) / 0.35)) * ease(min(1, (t1 - t) / 0.3))
    d = ImageDraw.Draw(im, "RGBA")
    f = ImageFont.truetype(FONT, 190)
    for i, s in enumerate(lines):
        d.text((W // 2, y + i * 200 - int((1 - u) * 60)), s, font=f, fill=YELLOW + (int(255 * u),), anchor="mm",
               stroke_width=14, stroke_fill=NAVY + (int(255 * u),))


def subscribe(im, t, t0):
    if t < t0:
        return
    u = ease(min(1, (t - t0) / 0.4))
    d = ImageDraw.Draw(im, "RGBA")
    f = ImageFont.truetype(FONT, 70)
    x0, y0 = W / 2 - 300, 1730 + (1 - u) * 200
    d.rounded_rectangle([x0, y0, x0 + 480, y0 + 120], 18, fill=(255, 255, 255, 255))
    d.text((x0 + 240, y0 + 60), "SUBSCRIBE", font=f, fill=(220, 20, 30), anchor="mm")
    d.rounded_rectangle([x0 + 480, y0, x0 + 600, y0 + 120], 18, fill=(220, 20, 30, 255))
    d.ellipse([x0 + 515, y0 + 30, x0 + 565, y0 + 80], fill=(255, 255, 255))
    d.rectangle([x0 + 505, y0 + 78, x0 + 575, y0 + 88], fill=(255, 255, 255))


def main(cfg_path):
    cfg = json.load(open(cfg_path))
    base = os.path.join(os.path.dirname(cfg_path), cfg["base"])
    out = os.path.join(os.path.dirname(cfg_path), cfg["out"])
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", base]))
    m = Mix()
    for ln in cfg["lines"]:
        if ln.get("say"):
            m.voice(ln["t"][0], ln["say"], voice=ln.get("voice", "af_heart"), speed=ln.get("speed", 0.95))
    wav = out + ".voice.wav"
    m.save(wav)
    rd = subprocess.Popen(["ffmpeg", "-v", "error", "-i", base, "-vf", f"scale=-2:{H},crop={W}:{H},fps={FPS}",
                           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    wr = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-i", base, "-i", wav, "-filter_complex",
                           f"[1:a]volume={cfg.get('music_gain', 0.5)}[m];[2:a]volume=1.6[v];[m][v]amix=inputs=2:duration=first:normalize=0[a]",
                           "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac",
                           "-shortest", out], stdin=subprocess.PIPE)
    n = 0
    while True:
        buf = rd.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        t = n / FPS
        im = Image.frombuffer("RGB", (W, H), buf).copy()
        if cfg.get("title"):
            title(im, cfg["title"], t, *cfg["title_t"])
        if cfg.get("badge") and cfg["title_t"][0] <= t < cfg["title_t"][1]:
            pill(im, cfg["badge"], 330 + 200 * len(cfg["title"]) - 40, (60, 35, 20, 230))
        for ln in cfg["lines"]:
            caption(im, ln["text"], t, ln["t"][0], ln["t"][1], tuple(ln.get("color", YELLOW)), y=ln.get("y", 1480))
        if cfg.get("subscribe_t") is not None:
            subscribe(im, t, cfg["subscribe_t"])
        wr.stdin.write(im.tobytes())
        n += 1
    wr.stdin.close(); wr.wait(); os.remove(wav)
    print("saved", out, n / FPS, "s")


if __name__ == "__main__":
    main(sys.argv[1])
