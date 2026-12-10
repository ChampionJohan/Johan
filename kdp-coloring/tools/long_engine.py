#!/usr/bin/env python3
"""가로(16:9, 1920x1080) 카툰 스토리 엔진 — 캐릭터 탄생 편. 세로 쇼츠(short_engine)와 같은 그림·이야기·음성(Kokoro)·자작 음악을 쓰되,
왼쪽 '그림책 그림 틀' + 오른쪽 '이야기 글'로 가로 구성한다.
사용: python3 -I tools/long_engine.py <out_dir> [coco kimmy ...]   (기본: kapi + shorts/ 아래 config.json 있는 친구 전원)"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import short_engine as se
from short_engine import ease, cutout, line_layer, paste_rgba, star, pencil, Mix, NAVY, RED, YELLOW, WHITE, GREEN, FONT

W, H, FPS = 1920, 1080, 24
PX, PY, PW, PH = 60, 70, 1040, 940          # 그림 틀
SHOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "shorts")
CREAM = (253, 247, 232)


def cover(img, zoom, panx, pany, w=PW, h=PH):
    sc = max(w / img.width, h / img.height) * zoom
    r = img.resize((int(img.width * sc) + 1, int(img.height * sc) + 1), Image.BILINEAR)
    x = int((r.width - w) * panx); y = int((r.height - h) * pany)
    return r.crop((x, y, x + w, y + h))


def paper():
    im = Image.new("RGB", (PW, PH), (255, 255, 255)); d = ImageDraw.Draw(im)
    for y in range(40, PH, 80):
        d.line([(0, y), (PW, y)], fill=(236, 240, 250), width=2)
    return im


def page():
    im = Image.new("RGB", (W, H), CREAM); d = ImageDraw.Draw(im)
    for y in range(40, H, 70):
        d.ellipse([20, y, 40, y + 20], fill=(222, 210, 188))
    return im


def fit_lines(d, lines, maxw, size):
    while size > 50:
        f = ImageFont.truetype(FONT, size)
        if all(d.textlength(s, font=f) <= maxw for s in lines):
            return f, size
        size -= 4
    return ImageFont.truetype(FONT, 50), 50


def story_text(im, lines, t, t0, t1, color):
    if not (t0 <= t < t1):
        return
    u = ease((t - t0) / 0.35)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    x0, x1 = PX + PW + 40, W - 50
    f, size = fit_lines(d, [s for s in lines if s], x1 - x0 - 40, 110)
    lh = int(size * 1.2); ln = [s for s in lines if s]
    cy = H // 2 + int((1 - u) * 40)
    top = cy - lh * len(ln) // 2
    d.rounded_rectangle([x0, top - 40, x1, top + lh * len(ln) + 20], 50, fill=(255, 255, 255, int(235 * u)), outline=NAVY + (int(255 * u),), width=6)
    for i, s in enumerate(ln):
        d.text(((x0 + x1) // 2, top + lh // 2 + i * lh), s, font=f, fill=color + (int(255 * u),), anchor="mm", stroke_width=7, stroke_fill=NAVY + (int(255 * u),))
    im.paste(Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB"))


def frame_on_page(pg, panel, tag, t):
    im = pg.copy(); d = ImageDraw.Draw(im)
    d.rounded_rectangle([PX - 14, PY - 14, PX + PW + 14, PY + PH + 14], 40, fill=(255, 255, 255), outline=NAVY, width=8)
    mask = Image.new("L", (PW, PH), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, PW - 1, PH - 1], 28, fill=255)
    im.paste(panel, (PX, PY), mask)
    f = ImageFont.truetype(FONT, 56)
    d.text((PX + PW + 40 + (W - 50 - PX - PW - 40) // 2, 120), tag, font=f, fill=RED, anchor="mm", stroke_width=5, stroke_fill=WHITE)
    d.text((PX + PW + 40 + (W - 50 - PX - PW - 40) // 2, H - 80), "Kapi's World Trip", font=ImageFont.truetype(FONT, 44), fill=NAVY, anchor="mm")
    return im


def end_card(im, t, t0):
    u = ease((t - t0) / 0.4)
    ov = Image.blend(im, Image.new("RGB", (W, H), (20, 25, 70)), 0.9 * u)
    d = ImageDraw.Draw(ov)
    d.text((W // 2, 470), "Kapi's World Trip", font=ImageFont.truetype(FONT, 150), fill=YELLOW, anchor="mm", stroke_width=7, stroke_fill=WHITE)
    d.text((W // 2, 650), "Friends. World. Stars.", font=ImageFont.truetype(FONT, 90), fill=WHITE, anchor="mm", stroke_width=5, stroke_fill=NAVY)
    return ov


def writer(out, wav):
    import subprocess
    return subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                             "-i", "-", "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-b:a", "160k",
                             "-shortest", out], stdin=subprocess.PIPE)


def sparkles(d, ox, oy, t, n=5, cx=PW // 2, cy=PH // 2):
    for k in range(n):
        star(d, ox + cx + 300 * math.cos(t * 2 + k * 1.3), oy + cy + 260 * math.sin(t * 2.3 + k * 1.3), 20, YELLOW)


def make(cfg, out, dur=30.0):
    """cfg: name, origin, line, color, kapi, group, t{hook..end}, cap{...}, v{...}, col{} (선택)"""
    name = cfg["name"]; T = cfg["t"]
    origin = Image.open(cfg["origin"]).convert("RGB"); group = Image.open(cfg["group"]).convert("RGB")
    line = line_layer(cfg["line"], (760, 860)); fr = cutout(cfg["color"], 860); kp = cutout(cfg["kapi"], 700)
    lh, lw = line.shape
    pap = paper(); pg = page()
    lay = Image.new("RGB", (lw, lh), (255, 255, 255)); lay.paste(fr, ((lw - fr.width) // 2, 0), fr); lay = np.array(lay).astype(np.float32)
    papn = np.array(pap).astype(np.float32)
    ox, oy = (PW - lw) // 2, PH - lh - 30
    page_line = papn[oy:oy + lh, ox:ox + lw] * line[..., None]
    yy = np.arange(lh)[:, None]; xx = np.arange(lw)[None, :]; wob = np.sin(xx / 38.0) * 22
    m = Mix(); m.a = np.zeros(int(se.SR * dur), np.float32); m.music(dur=dur)
    for k in ("hook", "s1", "s2", "c", "appear", "name", "together", "group"):
        v = cfg["v"][k]; m.voice(T[k], " ".join(v) if isinstance(v, list) else v)
    m.click(T["click"]); m.scratch(T["click"] + 0.5, 8); m.sparkle(T["color"])
    wav = out + ".wav"; m.save(wav)
    p = writer(out, wav)
    cap = cfg["cap"]; tag = f"{name} is Born!"
    for fi in range(int(FPS * dur)):
        t = fi / FPS; txt = None
        if t < T["click"]:
            z = 1.0 + 0.08 * t / T["click"]
            panel = cover(origin, z, 0.5, 0.15 + 0.5 * t / T["click"])
            dusk = ease((t - T["c"]) / 2.5)
            if dusk > 0:
                panel = ImageEnhance.Brightness(panel).enhance(1 - 0.35 * dusk)
            if t > T["c"] + 0.6:
                u = ease((t - T["c"] - 0.6) / 1.6); kk = kp.resize((int(kp.width * .8), int(kp.height * .8)), Image.LANCZOS)
                paste_rgba(panel, kk, PW + 40 - 460 * u - kk.width // 3, PH - kk.height - 20 + int(10 * math.sin(t * 8)))
            seq = [("hook", T["hook"], T["s1"]), ("s1", T["s1"], T["s2"]), ("s2", T["s2"], T["c"]), ("c", T["c"], T["click"])]
            for k, a, b in seq:
                if a <= t < b:
                    txt = (cap[k], a, b, (255, 217, 61) if k != "c" else (230, 57, 70))
        elif t < T["color"]:
            prog = ease((t - T["click"] - 0.3) / 3.0); front = prog * (lh + 120) - 60
            cv = papn.copy(); vis = ((yy + wob * 0.6) < front)
            cv[oy:oy + lh, ox:ox + lw] = np.where(vis[..., None], page_line, cv[oy:oy + lh, ox:ox + lw])
            panel = Image.fromarray(cv.astype(np.uint8))
            if prog < 1:
                pencil(ImageDraw.Draw(panel), ox + 200 + 300 * math.sin(t * 6), oy + int(front) + 30, 0.6)
            if t < T["click"] + 0.25:
                panel = Image.blend(panel, Image.new("RGB", (PW, PH), WHITE), 1 - (t - T["click"]) / 0.25)
            txt = (cap["appear"], T["click"] + 0.3, T["color"], (230, 57, 70))
        elif t < T["together"]:
            cprog = ease((t - T["color"]) / 2.0)
            if t < T["color"] + 2.2:
                front = lh - (cprog * (lh + 100) - 20); mask = (yy > front + wob * 0.8)
                cv = papn.copy(); cv[oy:oy + lh, ox:ox + lw] = np.where(mask[..., None], lay, page_line)
                panel = Image.fromarray(cv.astype(np.uint8)); d = ImageDraw.Draw(panel)
                if cprog < 1 and 0 < front < lh + 50:
                    for k in range(7):
                        star(d, ox + 60 + k * 100 + 20 * math.sin(t * 5 + k), oy + front + 15 * math.sin(t * 7 + k * 2), 24 + 8 * math.sin(t * 9 + k), YELLOW)
            else:
                s = 1 + 0.05 * math.sin((t - T["name"]) * 9) * math.exp(-max(0, t - T["name"]) * 0.5)
                panel = pap.copy(); spr = fr.resize((int(fr.width * s), int(fr.height * s)), Image.LANCZOS)
                paste_rgba(panel, spr, PW // 2 - spr.width // 2, PH - spr.height - 30)
                sparkles(ImageDraw.Draw(panel), 0, 0, t)
            txt = (cap["name"], T["name"], T["together"], (255, 217, 61))
        elif t < T["group"]:
            panel = pap.copy(); b1 = 1 + 0.03 * math.sin((t - T["together"]) * 6)
            s1 = fr.resize((int(fr.width * 0.72 * b1), int(fr.height * 0.72 * b1)), Image.LANCZOS)
            s2 = kp.resize((int(kp.width * 0.8), int(kp.height * 0.8)), Image.LANCZOS)
            paste_rgba(panel, s2, 40, PH - s2.height - 30 - int(8 * math.sin(t * 7)))
            paste_rgba(panel, s1, PW - 40 - s1.width, PH - s1.height - 30 - int(8 * math.sin(t * 7 + 1)))
            sparkles(ImageDraw.Draw(panel), 0, 0, t, cy=300)
            txt = (cap["together"], T["together"], T["group"], (40, 150, 90))
        else:
            tt = t - T["group"]
            panel = cover(group, 1.12 - 0.10 * ease(tt / 3.0), 0.5, 0.5)
            txt = (cap["group"], T["group"] + 0.2, T["end"], (255, 217, 61))
        im = frame_on_page(pg, panel, tag, t)
        if txt:
            story_text(im, txt[0], t, txt[1], txt[2], txt[3])
        if t >= T["end"]:
            im = end_card(im, t, T["end"])
        p.stdin.write(np.array(im).tobytes())
    p.stdin.close(); p.wait(); os.remove(wav)
    print("done", out)


def make_kapi(out, dur=30.0):
    f = f"{SHOTS}/kapi_birth"
    cap_img = Image.open(f"{f}/scene_capybara.png").convert("RGB"); gal = Image.open(f"{f}/scene_galaxy.png").convert("RGB")
    line = line_layer(f"{f}/kapi_line.png", (760, 860)); col = cutout(f"{f}/kapi_color.png", 860)
    lh, lw = line.shape; pap = paper(); papn = np.array(pap).astype(np.float32); pg = page()
    ox, oy = (PW - lw) // 2, PH - lh - 30
    page_line = papn[oy:oy + lh, ox:ox + lw] * line[..., None]
    lay = Image.new("RGB", (lw, lh), (255, 255, 255)); lay.paste(col, ((lw - col.width) // 2, 0), col); lay = np.array(lay).astype(np.float32)
    yy = np.arange(lh)[:, None]; xx = np.arange(lw)[None, :]; wob = np.sin(xx / 38.0) * 22
    V = [(0.5, "The calmest animal on Earth."), (3.8, "Everyone rests on his back."), (7.2, "But he dreams of the world."), (10.6, "Too far for a capybara?"),
         (14.8, "A pencil draws his wish."), (18.3, "But no color yet."), (22.3, "I am Kapi!"), (24.8, "Friends. The world."), (27.0, "And one day… the stars!")]
    m = Mix(); m.a = np.zeros(int(se.SR * dur), np.float32); m.music(dur=dur)
    for t0, s in V:
        m.voice(t0, s)
    m.scratch(15.0); m.sparkle(19.9); m.click(22.0)
    wav = out + ".wav"; m.save(wav); p = writer(out, wav)
    C = [((0.4, 3.5), ["The calmest", "animal on Earth"], (255, 217, 61)), ((3.7, 7.0), ["Everyone rests", "on his back"], (30, 42, 90)),
         ((7.2, 10.4), ["But he dreams", "of the world"], (30, 42, 90)), ((10.6, 14.6), ["Too far for", "a capybara?"], (230, 57, 70)),
         ((14.7, 18.2), ["A pencil draws", "his wish"], (255, 217, 61)), ((18.2, 19.8), ["But no", "color yet"], (230, 57, 70)),
         ((19.9, 22.0), ["Color gives", "him life"], (40, 150, 90)), ((22.3, 24.3), ["I am", "Kapi!"], (255, 217, 61)),
         ((24.8, 26.9), ["Friends.", "The world."], (255, 217, 61)), ((27.0, 28.8), ["And one day…", "the stars!"], (255, 217, 61))]
    for fi in range(int(FPS * dur)):
        t = fi / FPS
        if t < 14.6:
            panel = cover(cap_img, 1.0 + 0.1 * t / 14.6, 0.5, 0.3 + 0.2 * t / 14.6)
            dusk = ease((t - 7.0) / 6.0)
            if dusk > 0:
                panel = ImageEnhance.Brightness(panel).enhance(1 - 0.45 * dusk)
                panel = Image.blend(panel, Image.new("RGB", (PW, PH), (60, 70, 140)), 0.28 * dusk)
        elif t < 19.8:
            prog = ease((t - 15.0) / 3.0); front = prog * (lh + 120) - 60
            cv = papn.copy(); vis = ((yy + wob * 0.6) < front)
            cv[oy:oy + lh, ox:ox + lw] = np.where(vis[..., None], page_line, cv[oy:oy + lh, ox:ox + lw])
            panel = Image.fromarray(cv.astype(np.uint8))
            if t < 18.2:
                pencil(ImageDraw.Draw(panel), ox + 200 + 300 * math.sin(t * 6), oy + int(front) + 30, 0.6)
        elif t < 24.3:
            cprog = ease((t - 19.9) / 2.0)
            if t < 22.0:
                front = lh - (cprog * (lh + 100) - 20); mask = (yy > front + wob * 0.8)
                cv = papn.copy(); cv[oy:oy + lh, ox:ox + lw] = np.where(mask[..., None], lay, page_line)
                panel = Image.fromarray(cv.astype(np.uint8)); d = ImageDraw.Draw(panel)
                if cprog < 1 and 0 < front < lh + 50:
                    for k in range(7):
                        star(d, ox + 60 + k * 100 + 20 * math.sin(t * 5 + k), oy + front + 15 * math.sin(t * 7 + k * 2), 24 + 8 * math.sin(t * 9 + k), YELLOW)
            else:
                s = 1 + 0.05 * math.sin((t - 22.0) * 9) * math.exp(-(t - 22.0) * 0.5)
                panel = pap.copy(); spr = col.resize((int(col.width * s), int(col.height * s)), Image.LANCZOS)
                paste_rgba(panel, spr, PW // 2 - spr.width // 2, PH - spr.height - 30); sparkles(ImageDraw.Draw(panel), 0, 0, t)
        else:
            tt = t - 24.3
            panel = cover(gal, 1.15 - 0.10 * ease(tt / 5.7), 0.4, 0.55)
        im = frame_on_page(pg, panel, "Kapi is Born!", t)
        for (a, b), lines, colr in C:
            story_text(im, lines, t, a, b, colr)
        if t >= 28.8:
            im = end_card(im, t, 28.8)
        p.stdin.write(np.array(im).tobytes())
    p.stdin.close(); p.wait(); os.remove(wav)
    print("done", out)


if __name__ == "__main__":
    outdir = sys.argv[1]; os.makedirs(outdir, exist_ok=True)
    names = sys.argv[2:] or ["kapi", "coco", "kimmy", "bana", "jjinny", "rami", "panny", "bechu", "roasty"]
    for n in names:
        out = f"{outdir}/{n}.mp4"
        if n == "kapi":
            make_kapi(out)
            continue
        base = f"{SHOTS}/{n}"
        cfg = json.load(open(f"{base}/config.json"))
        if not os.path.exists(os.path.join(base, cfg["color"])) and os.path.exists(f"{base}/color_clean.png"):
            cfg["color"] = "color_clean.png"      # 찌니: 최종 색 파일
        for k in ("origin", "line", "color", "kapi", "group"):
            cfg[k] = os.path.normpath(os.path.join(base, cfg[k]))
        make(cfg, out)
