#!/usr/bin/env python3
"""가로 롱폼(1920x1080) 스토리 엔진 — 나레이션 없음, 캐릭터끼리 짧은 대화만(말풍선 + 캐릭터별 목소리).
입력: <folder>/scenes/NN.png(1920x1080 그림) + <folder>/script.json([{id, lines:[{who,text}]}]).
사용: python3 -I tools/story_engine.py longform/usa out.mp4 [--next Korea] [--clues liberty:2,band:2,...]"""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import short_engine as se
from short_engine import ease, star, Mix, FONT, NAVY, YELLOW, WHITE, RED

W, H, FPS = 1920, 1080, 24
PROFILES = {   # tools/ai_compose.py 와 같은 목소리 설정: (음색, 속도, 음높이)
    "Kapi": ("am_liam", 1.00, 1.00), "Coco": ("af_nova", 1.12, 1.10), "Kimmy": ("af_sky", 1.00, 1.07),
    "Bana": ("af_jessica", 1.07, 1.02), "Jjinny": ("am_eric", 1.02, 1.15), "Rami": ("am_puck", 1.10, 1.12),
    "Panny": ("af_heart", 1.08, 1.10), "Bechu": ("bm_fable", 1.05, 1.00), "Roasty": ("bf_emma", 1.00, 1.03)}
TAG = {"Kapi": (190, 105, 45), "Coco": (232, 98, 150), "Kimmy": (222, 80, 105), "Bana": (58, 108, 200), "Jjinny": (70, 160, 205),
       "Rami": (215, 150, 20), "Panny": (235, 110, 80), "Bechu": (60, 150, 80), "Roasty": (170, 60, 70)}


def kb(img, t, dur, k):
    """Ken Burns: 천천히 확대/이동 (장면마다 방향이 달라짐)."""
    u = min(max(t / max(dur, 0.1), 0.0), 1.0)
    z = 1.0 + 0.07 * (u if k % 2 == 0 else 1 - u)
    cw, ch = W / z, H / z
    px = [0.5, 0.35, 0.65, 0.5][k % 4]; py = [0.5, 0.45, 0.55, 0.4][(k // 2) % 4]
    x = min(max((W - cw) * (px + 0.1 * (u - 0.5)), 0), W - cw); y = min(max((H - ch) * py, 0), H - ch)
    return img.resize((W, H), Image.BILINEAR, box=(x, y, x + cw, y + ch))


def bubble(im, who, text, a):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    f = ImageFont.truetype(FONT, 76); tf = ImageFont.truetype(FONT, 46)
    tw = d.textlength(text, font=f); bw = max(tw + 110, 420); x0 = (W - bw) / 2; y0 = 70 + int((1 - a) * -30)
    al = int(255 * a)
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + 150], 60, fill=(255, 255, 255, int(240 * a)), outline=NAVY + (al,), width=7)
    d.text((W / 2, y0 + 78), text, font=f, fill=NAVY + (al,), anchor="mm")
    nw = d.textlength(who, font=tf) + 60
    d.rounded_rectangle([x0 + 24, y0 - 34, x0 + 24 + nw, y0 + 26], 30, fill=TAG.get(who, (90, 90, 90)) + (al,), outline=WHITE + (al,), width=4)
    d.text((x0 + 24 + nw / 2, y0 - 4), who, font=tf, fill=WHITE + (al,), anchor="mm")
    im.paste(Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB"))


def clue_bar(im, n, pop_t):
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([W - 560, 24, W - 24, 112], 44, fill=(255, 255, 255, 215), outline=NAVY, width=5)
    d.text((W - 535, 68), "Clues", font=ImageFont.truetype(FONT, 42), fill=NAVY, anchor="lm")
    for i in range(5):
        r = 24
        if i == n - 1 and pop_t is not None:
            r = 24 + 14 * math.exp(-pop_t * 4) * abs(math.cos(pop_t * 12))
        star(d, W - 400 + i * 74, 68, r, YELLOW if i < n else (210, 210, 210))
    return im


def end_card(im, t, t0, nxt):
    u = ease((t - t0) / 0.5)
    ov = Image.blend(im, Image.new("RGB", (W, H), (20, 25, 70)), 0.88 * u); d = ImageDraw.Draw(ov)
    d.text((W // 2, 430), "Kapi's World Trip", font=ImageFont.truetype(FONT, 150), fill=YELLOW, anchor="mm", stroke_width=7, stroke_fill=WHITE)
    d.text((W // 2, 610), "Friends. World. Stars.", font=ImageFont.truetype(FONT, 88), fill=WHITE, anchor="mm", stroke_width=5, stroke_fill=NAVY)
    if nxt:
        d.text((W // 2, 780), f"Next stop: {nxt}!", font=ImageFont.truetype(FONT, 76), fill=(150, 255, 190), anchor="mm", stroke_width=5, stroke_fill=NAVY)
    return ov


def main():
    folder, out = sys.argv[1], sys.argv[2]
    nxt = sys.argv[sys.argv.index("--next") + 1] if "--next" in sys.argv else ""
    clues = {}
    if "--clues" in sys.argv:
        for kv in sys.argv[sys.argv.index("--clues") + 1].split(","):
            k, v = kv.split(":"); clues[k] = int(v)
    script = json.load(open(f"{folder}/script.json"))
    imgs = [Image.open(f"{folder}/scenes/{i + 1:02d}.png").convert("RGB") for i in range(len(script))]
    m = Mix(); m.a = np.zeros(int(se.SR * 400), np.float32)
    t = 0.0; plan = []; clue_times = []
    for si, sc in enumerate(script):
        s0 = t; m.whoosh(s0 + 0.02, d=0.6, g=0.12) if si else None
        tt = s0 + 0.8; ln = []
        for li, l in enumerate(sc["lines"]):
            v, sp, pitch = PROFILES[l["who"]]
            dur = m.voice(tt, l["text"], voice=v, speed=sp, kid=pitch)
            ln.append((tt, tt + dur, l["who"], l["text"]))
            if clues.get(sc["id"]) == li:
                clue_times.append(tt + dur); m.sparkle(tt + dur + 0.1, gap=0.12)
            tt += dur + 0.45
        t = tt + 0.9
        plan.append((s0, t, ln))
    total = t + 4.0
    m.a = m.a[: int(se.SR * (total + 1))]
    m.music(dur=total, g=0.10, mood="adventure")
    wav = out + ".wav"; m.save(wav)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-b:a", "160k", "-shortest", out],
                         stdin=subprocess.PIPE)
    prev = None
    for fi in range(int(total * FPS)):
        tm = fi / FPS
        if tm >= plan[-1][1]:                                     # 엔딩
            si = len(plan) - 1
        else:
            si = next(i for i, (a, b, _) in enumerate(plan) if a <= tm < b)
        s0, s1, ln = plan[si]
        im = kb(imgs[si], tm - s0, s1 - s0, si)
        if si and tm - s0 < 0.4:
            im = Image.blend(kb(imgs[si - 1], plan[si - 1][1] - plan[si - 1][0], plan[si - 1][1] - plan[si - 1][0], si - 1), im, ease((tm - s0) / 0.4))
        for a, b, who, text in ln:
            if a - 0.05 <= tm < b + 0.35:
                bubble(im, who, text, ease((tm - a + 0.05) / 0.2) * (1 - ease((tm - b) / 0.35)))
        n = sum(1 for c in clue_times if c <= tm)
        if clues:
            pt = tm - max([c for c in clue_times if c <= tm], default=0) if n else None
            clue_bar(im, n, pt if pt is not None and pt < 1.2 else None)
        if tm < 3.0:
            d = ImageDraw.Draw(im, "RGBA"); a = ease(tm / 0.4) * (1 - ease((tm - 2.5) / 0.5))
            f = ImageFont.truetype(FONT, 92)
            d.text((W // 2, H - 110), "Kapi's World Trip · USA".replace("·", "-"), font=f, fill=(255, 217, 61, int(255 * a)), anchor="mm",
                   stroke_width=7, stroke_fill=(30, 42, 90, int(255 * a)))
        if tm >= plan[-1][1] - 0.5:
            im = end_card(im, tm, plan[-1][1] - 0.5, nxt)
        p.stdin.write(np.array(im).tobytes())
    p.stdin.close(); p.wait(); os.remove(wav)
    print("done", out, round(total, 1), "s")


if __name__ == "__main__":
    main()
