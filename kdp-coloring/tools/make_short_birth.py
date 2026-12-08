#!/usr/bin/env python3
"""캐릭터 탄생 쇼츠(9:16, 18초) 제작기 — H-S-C-R 구성, ffmpeg+PIL만 사용(무료).
사용: python3 tools/make_short_birth.py shorts/kapi_birth --name Kapi --lang en
폴더에 <name>_line.png(흑백 선화), <name>_color.png(컬러)가 있어야 한다.
구성(18초): 후크 0-2.5 / 셋업 2.5-6 / 갈등 6-10.2 (But…) / 해결 10.2-17 (Therefore…) / 엔딩 17-18 (빠른 퇴장 + 다음 편 예고)"""
import argparse, math, os, random, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, DUR = 1080, 1920, 24, 18
CREAM = (253, 253, 246)
NAVY, RED, YELLOW = (30, 42, 90), (230, 57, 70), (255, 217, 61)
F = lambda s: ImageFont.truetype("fonts/Fredoka-700.ttf", s)
FK = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", s)

TEXT = {
    "en": dict(hook="Who is {n}?", s1="Before {n}…", s2="just an empty page.", s3="No friends. No trips.",
               c1="Then a pencil moved…", c2="But he's only black & white!", r1="So we colored him in!",
               click="Click!", i1="I am {n}!", i2="Let's find friends!", end1="Kapi's World Trip", end2="Next: {nx}!"),
    "ko": dict(hook="{n}는 누구?", s1="{n}가 태어나기 전…", s2="텅 빈 종이 한 장.", s3="친구도, 여행도 없었어요.",
               c1="그때 연필이 움직였어요…", c2="하지만 아직 흑백뿐!", r1="그래서 색을 칠했어요!",
               click="찰칵!", i1="나는 {n}!", i2="친구를 찾으러 가자!", end1="Kapi's World Trip", end2="다음 친구: {nx}!"),
}


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def bounce(t):
    t = max(0.0, min(1.0, t))
    return 1 - abs(math.cos(t * math.pi * 2.5)) * (1 - t) ** 1.2


def load_chars(folder, name, box=(760, 1170), pos=(160, 500)):
    la = Image.open(f"{folder}/{name.lower()}_line.png").convert("L")
    a = np.array(la)
    ys, xs = np.where(a < 128)
    la = la.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)).resize(box, Image.LANCZOS)
    co = Image.open(f"{folder}/{name.lower()}_color.png").convert("RGB")
    b = np.array(co).astype(int)
    d = np.abs(b - b[5, 5]).sum(2) > 60
    ys, xs = np.where(d)
    co = co.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)).resize(box, Image.LANCZOS)
    from scipy import ndimage
    ca = np.array(co).astype(np.float32)
    near = np.abs(ca - np.array(CREAM, np.float32)).sum(2) < 40
    lab, _ = ndimage.label(near)
    border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])) - {0}
    bgm = np.isin(lab, list(border)).astype(np.float32)
    bgm = ndimage.gaussian_filter(bgm, 1.2)
    ca = ca * (1 - bgm[..., None]) + 255.0 * bgm[..., None]       # 배경을 종이 흰색으로
    return np.array(la).astype(np.float32) / 255, ca, box, pos


def page_bg():
    im = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([50, 150, W - 50, H - 150], 50, fill=(255, 255, 255), outline=(200, 190, 170), width=6)
    for y in range(240, H - 200, 90):                       # 스케치북 스프링 구멍
        d.ellipse([34, y, 62, y + 28], fill=(210, 200, 180))
    return np.array(im).astype(np.float32)


def paste(canvas, layer, pos, alpha=None):
    x, y = pos
    h, w = layer.shape[:2]
    reg = canvas[y:y + h, x:x + w]
    if alpha is None:
        canvas[y:y + h, x:x + w] = layer
    else:
        canvas[y:y + h, x:x + w] = reg * (1 - alpha[..., None]) + layer * alpha[..., None]


def text(img, s, y, size, fill, korean=False, stroke=NAVY, sw=10, dx=0, dy=0, scale=1.0):
    d = ImageDraw.Draw(img)
    f = (FK if korean else F)(int(size * scale))
    while d.textlength(s, font=f) > W - 120 and size > 30:
        size -= 4
        f = (FK if korean else F)(int(size * scale))
    d.text((W // 2 + dx, y + dy), s, font=f, fill=fill, anchor="mm", stroke_width=sw, stroke_fill=stroke)


def star(d, cx, cy, r, fill):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)


def pencil(d, x, y, ang=0.5, s=1.0):
    L, Wd = 220 * s, 38 * s
    ca, sa = math.cos(ang), math.sin(ang)
    def P(u, v): return (x + u * ca - v * sa, y + u * sa + v * ca)
    d.polygon([P(0, 0), P(60 * s, -Wd / 2), P(60 * s, Wd / 2)], fill=(240, 205, 160), outline=NAVY)
    d.polygon([P(0, 0), P(18 * s, -Wd / 6), P(18 * s, Wd / 6)], fill=(60, 60, 60))
    d.polygon([P(60 * s, -Wd / 2), P(L, -Wd / 2), P(L, Wd / 2), P(60 * s, Wd / 2)], fill=YELLOW, outline=NAVY)
    d.polygon([P(L, -Wd / 2), P(L + 40 * s, -Wd / 2), P(L + 40 * s, Wd / 2), P(L, Wd / 2)], fill=(240, 120, 140), outline=NAVY)


def make_audio(path, nx):
    sr = 44100
    n = sr * DUR
    a = np.zeros(n, np.float32)
    rng = np.random.default_rng(1)

    def add(t0, *sigs, g=1.0):
        m = max(len(x) for x in sigs)
        sig = sum(np.pad(x, (0, m - len(x))) for x in sigs)
        i = int(t0 * sr)
        sig = sig[: max(0, n - i)]
        a[i:i + len(sig)] += sig * g

    def tone(f, d, g=0.5, dec=6):
        t = np.arange(int(d * sr)) / sr
        return np.sin(2 * np.pi * f * t) * np.exp(-t * dec) * g

    add(0.05, tone(660, 0.25), tone(990, 0.25, 0.3))                       # 후크 팝
    t = np.arange(int(0.5 * sr)) / sr
    add(2.0, np.sin(2 * np.pi * (900 - 700 * t / 0.5) * t) * 0.25 * (1 - t / 0.5))   # 되감기
    for k in range(10):                                                     # 연필 사각사각
        t0 = 6.0 + k * 0.36
        m = int(0.28 * sr)
        nz = rng.standard_normal(m).astype(np.float32)
        nz = np.convolve(nz, np.ones(6) / 6, "same") * np.hanning(m) * 0.22
        add(t0, nz)
    add(9.6, tone(220, 0.35, 0.5, 5), tone(165, 0.4, 0.4, 5))              # But… 어두운 음
    for k, f in enumerate([523, 659, 784, 1047, 1319, 1568]):               # 색칠 반짝 음계
        add(10.4 + k * 0.45, tone(f, 0.5, 0.35, 5))
    m = int(0.06 * sr)                                                      # 카메라 찰칵
    add(14.0, rng.standard_normal(m).astype(np.float32) * np.hanning(m) * 0.7)
    add(14.07, tone(1800, 0.05, 0.3, 40))
    for k, f in enumerate([784, 988, 1175, 1568]):                          # 엔딩 징글
        add(15.2 + k * 0.18, tone(f, 0.4, 0.4, 5))
    add(17.1, tone(1047, 0.5, 0.4, 5), tone(1319, 0.5, 0.3, 5))
    a = np.clip(a, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((a * 32000).astype(np.int16).tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--name", default="Kapi")
    ap.add_argument("--next", default="Coco")
    ap.add_argument("--lang", default="en", choices=["en", "ko"])
    ap.add_argument("--out")
    a = ap.parse_args()
    ko = a.lang == "ko"
    T = {k: v.format(n=a.name, nx=a.next) for k, v in TEXT[a.lang].items()}
    line, color, box, pos = load_chars(a.folder, a.name)
    bg = page_bg()
    h, w = line.shape
    page_line = bg[pos[1]:pos[1] + h, pos[0]:pos[0] + w] * line[..., None]
    out = a.out or f"{a.folder}/{a.name.lower()}_birth_{a.lang}.mp4"
    wav = f"{a.folder}/_audio.wav"
    make_audio(wav, a.next)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-b:a", "128k", "-shortest", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    random.seed(3)
    yy = np.arange(h)[:, None]
    xx = np.arange(w)[None, :]
    wob = np.sin(xx / 38.0) * 22
    for fi in range(FPS * DUR):
        t = fi / FPS
        cv = bg.copy()
        im = None
        if t < 2.5:                                         # 1. 후크: 완성된 컬러 카피가 팡 → 되감기
            s = 0.55 + 0.45 * bounce(t / 0.9)
            ch = Image.fromarray(color.astype(np.uint8)).resize((int(w * s), int(h * s)), Image.LANCZOS)
            cx, cy = W // 2 - ch.width // 2, 1100 - ch.height // 2
            fade = 1 - ease((t - 2.0) / 0.5)
            base = Image.fromarray(bg.astype(np.uint8))
            tmp = Image.new("RGB", (W, H))
            tmp.paste(base)
            tmp.paste(ch, (cx, cy))
            cv = bg * (1 - fade) + np.array(tmp).astype(np.float32) * fade
            im = Image.fromarray(cv.astype(np.uint8))
            text(im, T["hook"], 250, 150, YELLOW, ko, dy=int(8 * math.sin(t * 8)))
            if t > 2.0:                                     # 되감기 줄무늬
                d = ImageDraw.Draw(im)
                for _ in range(10):
                    yv = random.randint(0, H)
                    d.rectangle([0, yv, W, yv + random.randint(2, 8)], fill=(255, 255, 255))
        elif t < 6.0:                                       # 2. 셋업: 빈 종이 + 위험 요소
            im = Image.fromarray(cv.astype(np.uint8))
            d = ImageDraw.Draw(im)
            pencil(d, 650 + 40 * math.sin(t * 2), 1000 + 30 * math.sin(t * 3), 0.6 + 0.1 * math.sin(t * 2))
            u = ease((t - 2.5) / 0.4)
            text(im, T["s1"], 380, 110, NAVY, ko, stroke=(255, 255, 255), sw=8, dy=int((1 - u) * -60))
            if t > 3.3:
                text(im, T["s2"], 520, 100, NAVY, ko, stroke=(255, 255, 255), sw=8)
            if t > 4.6:
                text(im, T["s3"], 1500, 90, RED, ko, stroke=(255, 255, 255), sw=8, dy=int(6 * math.sin(t * 10)))
        elif t < 10.2:                                      # 3. 갈등: 선이 그려지고 → But 흑백뿐
            prog = ease((t - 6.0) / 3.5)
            front = prog * (h + 120) - 60
            vis = ((yy + wob * 0.6) < front).astype(np.float32)
            reg = cv[pos[1]:pos[1] + h, pos[0]:pos[0] + w].copy()
            rl = np.where(vis[..., None] > 0, page_line, reg)
            cv[pos[1]:pos[1] + h, pos[0]:pos[0] + w] = rl
            im = Image.fromarray(cv.astype(np.uint8))
            d = ImageDraw.Draw(im)
            if t < 9.5:
                pencil(d, pos[0] + 200 + 300 * math.sin(t * 6), pos[1] + int(front) + 30, 0.6)
                text(im, T["c1"], 220, 100, NAVY, ko, stroke=(255, 255, 255), sw=8)
            else:
                s = 1 + 0.04 * math.sin((t - 9.5) * 30)
                text(im, T["c2"], 220, 88, RED, ko, stroke=(255, 255, 255), sw=8, scale=s)
        elif t < 13.6:                                      # 4. 해결: 그래서 색칠!
            cprog = ease((t - 10.2) / 2.8)
            front = h - (cprog * (h + 100) - 20)
            edge = front + wob * 0.8
            mask = (yy > edge).astype(np.float32)
            reg = cv[pos[1]:pos[1] + h, pos[0]:pos[0] + w]
            cv[pos[1]:pos[1] + h, pos[0]:pos[0] + w] = page_line * (1 - mask[..., None]) + color * mask[..., None]
            im = Image.fromarray(cv.astype(np.uint8))
            d = ImageDraw.Draw(im)
            for k in range(7):
                sx = pos[0] + 60 + k * 110 + 20 * math.sin(t * 5 + k)
                sy = pos[1] + front + 15 * math.sin(t * 7 + k * 2)
                if cprog < 1 and 0 < front < h + 50:
                    star(d, sx, sy, 24 + 8 * math.sin(t * 9 + k), YELLOW)
            text(im, T["r1"], 220, 100, (40, 150, 90), ko, stroke=(255, 255, 255), sw=8)
        else:                                               # 5. 클라이맥스: 찰칵 → 인사 → 엔딩(빠른 퇴장)
            s = 1 + 0.05 * math.sin((t - 13.6) * 9) * math.exp(-(t - 13.6) * 0.5)
            ch = Image.fromarray(color.astype(np.uint8)).resize((int(w * s), int(h * s)), Image.LANCZOS)
            base = Image.fromarray(bg.astype(np.uint8))
            base.paste(ch, (pos[0] + w // 2 - ch.width // 2, pos[1] + h - ch.height))
            im = base
            if 14.0 <= t < 14.2:
                fl = 1 - (t - 14.0) / 0.2
                im = Image.blend(im, Image.new("RGB", (W, H), (255, 255, 255)), fl)
            if 13.8 <= t < 15.0:
                text(im, T["click"], 250, 180, YELLOW, ko, dy=int(10 * math.sin(t * 12)))
            if 15.2 <= t < 17.0:
                text(im, T["i1"], 230, 150, YELLOW, ko)
                if t > 15.8:
                    text(im, T["i2"], 400, 92, NAVY, ko, stroke=(255, 255, 255), sw=8)
            if t >= 17.0:                                   # 엔딩 카드
                u = ease((t - 17.0) / 0.25)
                ov = Image.new("RGB", (W, H), (30, 42, 90))
                im = Image.blend(im, ov, 0.88 * u)
                text(im, T["end1"], 800, 112, YELLOW, False, stroke=(255, 255, 255), sw=6)
                text(im, "USA · Korea · England", 940, 62, (255, 255, 255), False, stroke=NAVY, sw=4)
                text(im, T["end2"], 1180, 100, (255, 190, 200), ko, stroke=NAVY, sw=6)
        p.stdin.write(np.array(im.convert("RGB")).tobytes())
    p.stdin.close()
    p.wait()
    print("완료:", out)


if __name__ == "__main__":
    main()
