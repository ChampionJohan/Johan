#!/usr/bin/env python3
"""카피 탄생 쇼츠 v2 (30초, 영어 전용, 세계·우주 세계관) — H-S-C-R + 오픈 루프.
사용: python3 tools/make_short_origin.py shorts/kapi_birth
필요 파일(폴더): scene_capybara.png, scene_galaxy.png, kapi_line.png, kapi_color.png
국가명(미국·한국·영국)은 자막에 넣지 않는다 — 앞으로 전 세계, 우주까지 가는 시리즈이므로."""
import math, os, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance
sys.path.insert(0, os.path.dirname(__file__))
from make_short_birth import (W, H, FPS, CREAM, NAVY, RED, YELLOW, ease, bounce, load_chars, page_bg,
                              text, star, pencil)

DUR = 30
GREEN = (40, 150, 90)
WHITE = (255, 255, 255)


def cover(img, zoom=1.0, pan=0.5, ty=0.5):
    """9:16 화면에 꽉 채우기(zoom 배율, pan 0~1 가로 위치)."""
    s = H / img.height * zoom
    w, h = int(img.width * s), int(img.height * s)
    im = img.resize((w, h), Image.LANCZOS)
    x = int((w - W) * pan)
    y = int((h - H) * ty)
    return im.crop((x, y, x + W, y + H))


def make_audio(path):
    sr = 44100
    n = sr * DUR
    a = np.zeros(n, np.float32)
    rng = np.random.default_rng(2)

    def add(t0, *sigs, g=1.0):
        m = max(len(x) for x in sigs)
        sig = sum(np.pad(x, (0, m - len(x))) for x in sigs)
        i = int(t0 * sr)
        sig = sig[: max(0, n - i)]
        a[i:i + len(sig)] += sig * g

    def tone(f, d, g=0.4, dec=3.0):
        t = np.arange(int(d * sr)) / sr
        return np.sin(2 * np.pi * f * t) * np.exp(-t * dec) * g * (1 - np.exp(-t * 80))

    def pad(t0, notes, d, g=0.10):
        t = np.arange(int(d * sr)) / sr
        env = np.minimum(1, t / 0.8) * np.minimum(1, (d - t) / 0.8)
        add(t0, *[np.sin(2 * np.pi * f * t) * env * g for f in notes])

    pad(0, [262, 330, 392], 9.5)                      # 평화로운 C (카피바라 파트)
    pad(9.5, [220, 262, 330], 5.5)                    # 그리움 Am
    pad(15, [175, 220, 262], 4.8, 0.09)               # 쓸쓸 F
    pad(19.8, [262, 330, 392, 523], 4.5, 0.11)        # 색이 들어오는 밝은 C
    pad(24.3, [294, 370, 440, 587], 5.7, 0.10)        # 우주 D
    for k, f in enumerate([523, 659, 784, 659, 523, 784, 1047, 784]):      # 잔잔한 멜로디(도입)
        add(0.3 + k * 1.1, tone(f, 1.2, 0.18, 2.5))
    add(3.0, tone(880, 0.3, 0.2, 5))
    for k in range(9):                                                      # 연필 사각사각
        m = int(0.3 * sr)
        nz = np.convolve(rng.standard_normal(m).astype(np.float32), np.ones(6) / 6, "same") * np.hanning(m) * 0.2
        add(15.4 + k * 0.38, nz)
    add(18.3, tone(220, 0.5, 0.45, 4), tone(165, 0.5, 0.35, 4))             # But…
    for k, f in enumerate([523, 659, 784, 1047, 1319, 1568]):               # 색칠 반짝 음계
        add(19.9 + k * 0.4, tone(f, 0.6, 0.3, 4))
    m = int(0.06 * sr)
    add(22.0, rng.standard_normal(m).astype(np.float32) * np.hanning(m) * 0.7)  # 찰칵
    add(22.07, tone(1800, 0.06, 0.3, 40))
    for k, f in enumerate([784, 988, 1175, 1568]):                          # 'I am Kapi!'
        add(22.4 + k * 0.16, tone(f, 0.5, 0.35, 4))
    for k, f in enumerate([523, 784, 1047, 1568, 2093]):                    # 우주로! 반짝
        add(25.0 + k * 0.5, tone(f, 0.9, 0.22, 3))
    add(28.8, tone(1047, 0.8, 0.35, 4), tone(1319, 0.8, 0.3, 4), tone(1568, 0.8, 0.25, 4))
    a = np.clip(a, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((a * 30000).astype(np.int16).tobytes())


def cap(im, s, y, size, fill, t0, t1, t, stroke=NAVY, sw=9, rise=True):
    """t0~t1 동안 보이는 자막(페이드인 + 살짝 위로)."""
    if t0 <= t < t1:
        u = ease((t - t0) / 0.35)
        text(im, s, int(y + (1 - u) * 40 * rise), size, fill, stroke=stroke, sw=sw)


def main():
    folder = sys.argv[1]
    cap_img = Image.open(f"{folder}/scene_capybara.png").convert("RGB")
    gal_img = Image.open(f"{folder}/scene_galaxy.png").convert("RGB")
    line, color, box, pos = load_chars(folder, "Kapi")
    h, w = line.shape
    bg = page_bg()
    page_line = bg[pos[1]:pos[1] + h, pos[0]:pos[0] + w] * line[..., None]
    wav = f"{folder}/_audio.wav"
    make_audio(wav)
    out = f"{folder}/kapi_origin_30s_en.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                          "-c:a", "aac", "-b:a", "128k", "-shortest", out], stdin=subprocess.PIPE)
    yy = np.arange(h)[:, None]
    xx = np.arange(w)[None, :]
    wob = np.sin(xx / 38.0) * 22
    random.seed(5)
    for fi in range(FPS * DUR):
        t = fi / FPS
        if t < 15.0:                                        # ① 후크 + ② 셋업 + ③ 갈등 전반: 실제 카피바라
            zoom = 1.12 + 0.10 * (t / 15)
            pan = 0.5 - 0.12 * math.sin(t / 15 * math.pi)
            im = cover(cap_img, zoom, pan, 0.55)
            dusk = ease((t - 9.5) / 4.5)                    # 점점 해가 지고 쓸쓸해짐
            if dusk > 0:
                im = ImageEnhance.Brightness(im).enhance(1 - 0.45 * dusk)
                tint = Image.new("RGB", (W, H), (60, 70, 140))
                im = Image.blend(im, tint, 0.28 * dusk)
            cap(im, "The calmest animal on Earth.", 230, 98, YELLOW, 0.4, 3.4, t)
            cap(im, "Why does everyone love him?", 380, 72, WHITE, 1.9, 3.4, t)
            cap(im, "He never rushes.", 230, 100, WHITE, 3.5, 5.6, t)
            cap(im, "He never fights.", 230, 100, WHITE, 5.6, 7.6, t)
            cap(im, "So everyone rests on his back.", 230, 88, YELLOW, 7.6, 9.6, t)
            cap(im, "But one night…", 230, 100, WHITE, 9.8, 11.4, t)
            cap(im, "he dreamed of the whole world.", 230, 84, WHITE, 11.4, 13.1, t)
            cap(im, "But how can a capybara go so far?", 230, 76, (255, 150, 160), 13.1, 15.0, t)
        elif t < 19.8:                                      # ③ 갈등 후반: 연필이 소원을 그린다 → But 흑백
            fade = ease((t - 15.0) / 0.5)
            cv = bg.copy()
            prog = ease((t - 15.4) / 3.2)
            front = prog * (h + 120) - 60
            vis = ((yy + wob * 0.6) < front).astype(np.float32)
            reg = cv[pos[1]:pos[1] + h, pos[0]:pos[0] + w]
            cv[pos[1]:pos[1] + h, pos[0]:pos[0] + w] = np.where(vis[..., None] > 0, page_line, reg)
            im = Image.fromarray(cv.astype(np.uint8))
            prev = cover(cap_img, 1.22, 0.38, 0.55)
            prev = ImageEnhance.Brightness(prev).enhance(0.55)
            if fade < 1:
                im = Image.blend(prev, im, fade)
            d = ImageDraw.Draw(im)
            if t < 18.4:
                pencil(d, pos[0] + 200 + 300 * math.sin(t * 6), pos[1] + int(front) + 30, 0.6)
                cap(im, "Then a pencil drew his wish.", 230, 90, NAVY, 15.3, 18.4, t, stroke=WHITE)
            else:
                s = 1 + 0.04 * math.sin((t - 18.4) * 30)
                text(im, "But he was only black & white.", 230, 84, RED, stroke=WHITE, sw=8, scale=s)
        elif t < 24.3:                                      # ④ 해결: 색이 입혀지고 찰칵, 이름
            cv = bg.copy()
            cprog = ease((t - 19.9) / 2.2)
            front = h - (cprog * (h + 100) - 20)
            mask = (yy > front + wob * 0.8).astype(np.float32)
            if t < 22.0:
                cv[pos[1]:pos[1] + h, pos[0]:pos[0] + w] = page_line * (1 - mask[..., None]) + color * mask[..., None]
                im = Image.fromarray(cv.astype(np.uint8))
                d = ImageDraw.Draw(im)
                for k in range(7):
                    if cprog < 1 and 0 < front < h + 50:
                        star(d, pos[0] + 60 + k * 110 + 20 * math.sin(t * 5 + k), pos[1] + front + 15 * math.sin(t * 7 + k * 2),
                             24 + 8 * math.sin(t * 9 + k), YELLOW)
                cap(im, "Color gave him life!", 230, 100, GREEN, 19.9, 22.0, t, stroke=WHITE)
            else:
                s = 1 + 0.05 * math.sin((t - 22.0) * 9) * math.exp(-(t - 22.0) * 0.5)
                ch = Image.fromarray(color.astype(np.uint8)).resize((int(w * s), int(h * s)), Image.LANCZOS)
                im = Image.fromarray(bg.astype(np.uint8))
                im.paste(ch, (pos[0] + w // 2 - ch.width // 2, pos[1] + h - ch.height))
                if t < 22.2:
                    im = Image.blend(im, Image.new("RGB", (W, H), WHITE), 1 - (t - 22.0) / 0.2)
                if t < 22.4:
                    text(im, "Click!", 230, 170, YELLOW, dy=int(10 * math.sin(t * 12)))
                else:
                    text(im, "I am Kapi!", 220, 150, YELLOW)
        else:                                               # ⑤ 클라이맥스: 세계 너머 우주까지 → 엔딩
            tt = t - 24.3
            zoom = 1.30 - 0.18 * ease(tt / 5.7)
            im = cover(gal_img, zoom, 0.30, 0.62 - 0.1 * ease(tt / 5.7))
            if t < 24.9:
                im = Image.blend(Image.fromarray(bg.astype(np.uint8)), im, ease((t - 24.3) / 0.6))
            cap(im, "Let's travel the world,", 230, 96, YELLOW, 24.9, 27.3, t)
            cap(im, "find friends and learn together!", 360, 74, WHITE, 25.7, 27.3, t)
            cap(im, "And someday… even the stars!", 230, 92, YELLOW, 27.3, 28.8, t)
            if t >= 28.8:                                   # 엔딩 카드: 인사말 없이 바로 끝
                u = ease((t - 28.8) / 0.3)
                im = Image.blend(im, Image.new("RGB", (W, H), (20, 25, 70)), 0.85 * u)
                text(im, "Kapi's World Trip", 820, 118, YELLOW, stroke=WHITE, sw=6)
                text(im, "Friends. World. Stars.", 1000, 74, WHITE, stroke=NAVY, sw=5)
        p.stdin.write(np.array(im.convert("RGB")).tobytes())
    p.stdin.close()
    p.wait()
    os.remove(wav)
    print("완료:", out)


if __name__ == "__main__":
    main()
