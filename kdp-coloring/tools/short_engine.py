#!/usr/bin/env python3
"""Kapi World Shorts 제작 엔진 — 30초, 9:16, 영어 음성(Kokoro, 무료·오프라인·Apache-2.0) + 큰 두 줄 자막.
저작권: 음악·효과음은 이 코드가 직접 합성한 소리뿐(기존 곡 사용 금지). 그림은 우리 오리지널 캐릭터.
사용:
  python3 tools/short_engine.py kapi   shorts/kapi_birth
  python3 tools/short_engine.py friend shorts/coco   (shorts/coco/config.json 필요)
config.json 예: {"name":"Coco","origin":"origin.png","line":"line.png","color":"color.png","kapi":"../kapi_birth/kapi_color.png",
 "group":"../kapi_birth/group.png","hook":["Who is","Kapi's twin?"],"s1":[...],"s2":[...],"c":[...],"name_line":["I am","Coco!"],
 "together":["Together","we grow!"],"voice":{...}} — 모든 문구는 [윗줄, 아랫줄]."""
import json, math, os, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFont
from scipy import ndimage

W, H, FPS, DUR = 1080, 1920, 24, 30
CREAM = (253, 253, 246)
NAVY, RED, YELLOW, WHITE, GREEN = (30, 42, 90), (230, 57, 70), (255, 217, 61), (255, 255, 255), (40, 150, 90)
FONT = os.path.join(os.path.dirname(__file__), "..", "fonts", "Jua.ttf")
MODEL = os.environ.get("KOKORO_DIR", "/home/user/Johan/.cache_models")
SR = 44100


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def bounce(t):
    t = max(0.0, min(1.0, t))
    return 1 - abs(math.cos(t * math.pi * 2.5)) * (1 - t) ** 1.2


# ---------------------------------------------------------------- 그림 처리
def cover(img, zoom=1.0, pan=0.5, ty=0.5):
    s = H / img.height * zoom
    w, h = int(img.width * s), int(img.height * s)
    im = img.resize((max(w, W), h), Image.LANCZOS)
    x = int((im.width - W) * pan)
    y = int((h - H) * ty)
    return im.crop((x, y, x + W, y + H))


def cutout(path, height):
    """크림색 배경을 지운 RGBA 캐릭터(높이 height)."""
    im = Image.open(path).convert("RGB")
    a = np.array(im).astype(np.float32)
    near = np.abs(a - a[4, 4]).sum(2) < 40
    lab, _ = ndimage.label(near)
    border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])) - {0}
    bg = ndimage.gaussian_filter(np.isin(lab, list(border)).astype(np.float32), 1.2)
    ys, xs = np.where(bg < 0.5)
    box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    rgba = np.dstack([a, (1 - bg) * 255]).astype(np.uint8)
    out = Image.fromarray(rgba, "RGBA").crop(box)
    return out.resize((int(out.width * height / out.height), height), Image.LANCZOS)


def line_layer(path, box):
    """선화를 비율 유지로 box 높이에 맞추고 가운데 정렬(색 캐릭터와 모양이 어긋나지 않게)."""
    la = Image.open(path).convert("L")
    a = np.array(la)
    ys, xs = np.where(a < 128)
    la = la.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    sc = min(box[0] / la.width, box[1] / la.height)
    la = la.resize((int(la.width * sc), int(la.height * sc)), Image.LANCZOS)
    cv = Image.new("L", box, 255)
    cv.paste(la, ((box[0] - la.width) // 2, box[1] - la.height))
    return np.array(cv).astype(np.float32) / 255


def page_bg():
    im = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([50, 150, W - 50, H - 150], 50, fill=WHITE, outline=(200, 190, 170), width=6)
    for y in range(240, H - 200, 90):
        d.ellipse([34, y, 62, y + 28], fill=(210, 200, 180))
    return im


def paste_rgba(base, spr, x, y):
    base.paste(spr, (int(x), int(y)), spr)


# ---------------------------------------------------------------- 자막 (두 줄, 큼)
CAP_SIZE = 128            # 모든 자막 동일 크기(전문가 규칙). 줄이 넘치면 문구를 줄인다.


def _kern_text(d, cx, cy, s, f, fill, stroke_w, stroke_fill, size):
    """"Jj"처럼 Jua 글꼴에서 벌어지는 글자쌍을 붙여서 그린다(가운데 정렬)."""
    pull = -int(size * 0.17)
    xs, x = [], 0.0
    for i, ch in enumerate(s):
        xs.append(x)
        x += d.textlength(ch, font=f)
        if s[i:i + 2] == "Jj":
            x += pull
    x0 = cx - x / 2
    for ch, xx in zip(s, xs):
        d.text((x0 + xx, cy), ch, font=f, fill=fill, anchor="lm", stroke_width=stroke_w, stroke_fill=stroke_fill)


def caption(im, lines, t, t0, t1, color=YELLOW, size=None, y=250):
    """lines=[윗줄, 아랫줄]. 모든 자막 크기 동일(CAP_SIZE) + 반투명 판. t0~t1 사이만 표시."""
    size = CAP_SIZE
    if not (t0 <= t < t1):
        return
    u = ease((t - t0) / 0.3)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    fonts = []
    for s in lines:
        f = ImageFont.truetype(FONT, size)
        if d.textlength(s, font=f) > W - 120:
            raise ValueError(f"자막이 너무 깁니다(줄여 주세요): {s!r}")
        fonts.append(f)
    lh = int(size * 1.12)
    top = y - lh // 2 + int((1 - u) * -50)
    bw = max(d.textlength(s, font=f) for s, f in zip(lines, fonts)) + 90
    d.rounded_rectangle([W / 2 - bw / 2, top - 30, W / 2 + bw / 2, top + lh * len(lines) + 10], 50, fill=(0, 0, 40, int(120 * u)))
    for i, (s, f) in enumerate(zip(lines, fonts)):
        if "Jj" in s:
            _kern_text(d, W // 2, top + lh // 2 + i * lh, s, f, color + (int(255 * u),), 10, NAVY + (int(255 * u),), size)
            continue
        d.text((W // 2, top + lh // 2 + i * lh), s, font=f, fill=color + (int(255 * u),), anchor="mm",
               stroke_width=10, stroke_fill=NAVY + (int(255 * u),))
    im.paste(Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB"))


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
    P = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca)
    d.polygon([P(0, 0), P(60 * s, -Wd / 2), P(60 * s, Wd / 2)], fill=(240, 205, 160), outline=NAVY)
    d.polygon([P(0, 0), P(18 * s, -Wd / 6), P(18 * s, Wd / 6)], fill=(60, 60, 60))
    d.polygon([P(60 * s, -Wd / 2), P(L, -Wd / 2), P(L, Wd / 2), P(60 * s, Wd / 2)], fill=YELLOW, outline=NAVY)
    d.polygon([P(L, -Wd / 2), P(L + 40 * s, -Wd / 2), P(L + 40 * s, Wd / 2), P(L, Wd / 2)], fill=(240, 120, 140), outline=NAVY)


# ---------------------------------------------------------------- 오디오 (직접 합성 + Kokoro 음성)
class Mix:
    def __init__(self):
        self.a = np.zeros(SR * DUR, np.float32)
        self.rng = np.random.default_rng(7)
        self.kokoro = None

    def add(self, t0, *sigs, g=1.0):
        m = max(len(x) for x in sigs)
        sig = sum(np.pad(x, (0, m - len(x))) for x in sigs)
        i = int(t0 * SR)
        sig = sig[: max(0, len(self.a) - i)]
        self.a[i:i + len(sig)] += sig * g

    def tone(self, f, d, g=0.4, dec=3.0):
        t = np.arange(int(d * SR)) / SR
        return np.sin(2 * np.pi * f * t) * np.exp(-t * dec) * g * (1 - np.exp(-t * 80))

    def pad(self, t0, notes, d, g=0.05):
        t = np.arange(int(d * SR)) / SR
        env = np.minimum(1, t / 0.8) * np.minimum(1, (d - t) / 0.8)
        self.add(t0, *[np.sin(2 * np.pi * f * t) * env * g for f in notes])

    MOODS = {   # 영상마다 다른 음악: (bpm, 코드 진행, 멜로디 패턴, 음색 감쇠)
        "lullaby": (66, [0, 5, 3, 4], [[0, 2, 4, 2], [2, 4, 5, 4], [4, 5, 4, 2], [2, 1, 0, 0]], 3.2),
        "happy": (104, [0, 4, 5, 3], [[0, 2, 4, 5], [4, 2, 4, 2], [5, 4, 2, 0], [2, 4, 2, 0]], 4.5),
        "adventure": (116, [5, 3, 0, 4], [[4, 5, 4, 2], [5, 5, 4, 2], [4, 2, 4, 5], [4, 2, 1, 0]], 5.0),
        "dreamy": (80, [3, 0, 4, 5], [[2, 4, 2, 0], [4, 5, 4, 2], [5, 4, 2, 4], [2, 0, 0, 0]], 2.4),
    }

    def music(self, dur=30.0, g=0.16, mood="lullaby", shift=0, t0_start=0.0):
        """잔잔한 오르골 자장가(자작 코드 진행 C-Am-F-G 아르페지오 + 부드러운 패드 + 에코). 저작권 없음."""
        bpm, prog, mel, dec = self.MOODS[mood]; beat = 60 / bpm
        k = 2 ** (shift / 12)
        base = {0: ([261.6, 329.6, 392.0], 523.3), 5: ([220.0, 261.6, 329.6], 440.0), 3: ([174.6, 220.0, 261.6], 440.0),
                4: ([196.0, 246.9, 293.7], 392.0)}
        chords = [([f * k for f in base[c][0]], base[c][1] * k) for c in prog]
        scale = [f * k for f in (523.3, 587.3, 659.3, 698.5, 783.99, 880.0)]
        out = np.zeros(int(dur * SR), np.float32)

        def bell(f, d, a):
            t = np.arange(int(d * SR)) / SR
            w = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) + 0.12 * np.sin(2 * np.pi * 3 * f * t)
            return (w * np.exp(-t * dec) * np.minimum(1, t / 0.01) * a).astype(np.float32)

        bar = 0; t0 = 0.0
        while t0 < dur:
            ch, top = chords[bar % 4]
            for k in range(8):                                   # 8분음표 아르페지오
                f = ch[[0, 1, 2, 1][k % 4]]
                b = bell(f, 1.6, 0.5); i = int((t0 + k * beat / 2) * SR)
                seg = out[i:i + len(b)]; seg += b[:len(seg)]
            for k, n in enumerate(mel[bar % 4]):                 # 멜로디(느린 4분음표)
                b = bell(scale[n], 2.2, 0.55); i = int((t0 + k * beat) * SR)
                seg = out[i:i + len(b)]; seg += b[:len(seg)]
            tt = np.arange(int(4 * beat * SR)) / SR              # 낮은 패드
            env = np.minimum(1, tt / 0.6) * np.minimum(1, (4 * beat - tt) / 0.6)
            pad = sum(np.sin(2 * np.pi * f / 2 * tt) for f in ch) * env * 0.12
            i = int(t0 * SR); seg = out[i:i + len(pad)]; seg += pad[:len(seg)].astype(np.float32)
            t0 += 4 * beat; bar += 1
        for dly, fb in ((0.38, 0.35), (0.61, 0.22)):             # 에코(공간감)
            n = int(dly * SR); e = out.copy(); e[n:] += out[:-n] * fb; out = e
        fade = np.minimum(1, np.arange(len(out)) / (1.5 * SR)) * np.minimum(1, (len(out) - np.arange(len(out))) / (2.0 * SR))
        self.add(t0_start, out * fade * g)

    def scratch(self, t0, n=8, gap=0.38):
        for k in range(n):
            m = int(0.3 * SR)
            nz = np.convolve(self.rng.standard_normal(m).astype(np.float32), np.ones(6) / 6, "same") * np.hanning(m) * 0.12
            self.add(t0 + k * gap, nz)

    def click(self, t0):
        m = int(0.06 * SR)
        self.add(t0, self.rng.standard_normal(m).astype(np.float32) * np.hanning(m) * 0.5)
        self.add(t0 + 0.07, self.tone(1800, 0.06, 0.25, 40))

    # ---- 액션 음악·효과음 ----------------------------------------------------
    def _noise(self, d):
        return self.rng.standard_normal(int(d * SR)).astype(np.float32)

    def kick(self, t0, g=0.9):
        t = np.arange(int(0.22 * SR)) / SR
        f = 45 + 95 * np.exp(-t * 28)
        ph = 2 * np.pi * np.cumsum(f) / SR
        self.add(t0, (np.sin(ph) * np.exp(-t * 11) * g).astype(np.float32))

    def snare(self, t0, g=0.45):
        n = self._noise(0.18); n = n - np.convolve(n, np.ones(8) / 8, "same")      # 고음 위주 잡음
        t = np.arange(len(n)) / SR
        self.add(t0, (n * np.exp(-t * 22) * g + np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30) * g * 0.6).astype(np.float32))

    def hat(self, t0, g=0.14, d=0.05):
        n = self._noise(d); n = n - np.convolve(n, np.ones(4) / 4, "same")
        self.add(t0, (n * np.exp(-np.arange(len(n)) / SR * 90) * g).astype(np.float32))

    def bass(self, t0, f, d=0.22, g=0.5):
        t = np.arange(int(d * SR)) / SR
        w = sum(np.sin(2 * np.pi * f * h * t) / h for h in (1, 2, 3, 4))
        self.add(t0, (w * np.exp(-t * 7) * np.minimum(1, t / 0.004) * g * 0.45).astype(np.float32))

    def pluck(self, t0, f, d=0.3, g=0.2):
        t = np.arange(int(d * SR)) / SR
        w = sum(np.sin(2 * np.pi * f * h * t) / h for h in range(1, 7))
        self.add(t0, (w * np.exp(-t * 12) * np.minimum(1, t / 0.003) * g * 0.35).astype(np.float32))

    def boom(self, t0, g=1.0):
        t = np.arange(int(1.4 * SR)) / SR
        f = 38 + 60 * np.exp(-t * 6)
        ph = 2 * np.pi * np.cumsum(f) / SR
        n = self._noise(1.4); n = np.convolve(n, np.ones(30) / 30, "same")
        self.add(t0, (np.sin(ph) * np.exp(-t * 2.8) * g * 0.9 + n * np.exp(-t * 6) * g * 0.7).astype(np.float32))

    def riser(self, t0, d=1.6, g=0.5):
        n = int(d * SR); t = np.arange(n) / SR
        nz = self._noise(d); k = max(2, int(60 - 52 * 1))
        nz = nz - np.convolve(nz, np.ones(24) / 24, "same") * 0.9
        f = 200 + 1500 * (t / d) ** 2
        tone = np.sin(2 * np.pi * np.cumsum(f) / SR)
        env = (t / d) ** 2.2
        self.add(t0, ((nz * 0.5 + tone * 0.35) * env * g).astype(np.float32))

    def action_music(self, cuts, resolve, dur=30.0):
        """긴장감 있는 액션 음악: 에이마이너 126bpm. cuts=장면 전환 시각(붐+라이저), resolve=해결 시각(드럼 멈추고 밝은 화음)."""
        bpm = 126; beat = 60 / bpm
        roots = [55.0, 43.65, 49.0, 41.2]            # A F G E
        arps = [[220.0, 261.6, 329.6], [174.6, 220.0, 261.6], [196.0, 246.9, 293.7], [164.8, 207.7, 246.9]]
        t = 0.0; bar = 0
        first = cuts[0] if cuts else 5.0
        while t < resolve - 0.01:
            inten = min(1.0, 0.45 + 0.55 * t / max(1.0, resolve))
            r = roots[bar % 4]; ar = arps[bar % 4]
            for b in range(4):
                tb = t + b * beat
                if tb >= resolve: break
                if tb < first - 0.2:                                  # 도입: 심장 박동 + 낮은 드론
                    if b in (0, 2): self.kick(tb, 0.35)
                    self.bass(tb, r * 2, 0.9, 0.18)
                    if b % 2 == 0: self.pluck(tb + beat / 2, ar[(b // 2) % 3] * 2, 0.4, 0.07)
                    continue
                self.kick(tb, 0.75 * inten + 0.15)
                if b in (1, 3): self.snare(tb, 0.35 * inten)
                for h in range(2):
                    self.hat(tb + h * beat / 2, 0.1 * inten, 0.05)
                self.hat(tb + beat * 0.25, 0.05 * inten, 0.03); self.hat(tb + beat * 0.75, 0.05 * inten, 0.03)
                self.bass(tb, r, beat * 0.45, 0.45 * inten + 0.1); self.bass(tb + beat / 2, r * 2, beat * 0.4, 0.3 * inten)
                for q in range(4):                                       # 16분 아르페지오
                    self.pluck(tb + q * beat / 4, ar[(b + q) % 3] * (2 if q % 2 else 1), 0.2, 0.18 * inten)
            t += 4 * beat; bar += 1
        for c in cuts:
            self.boom(c, 0.9); self.riser(c - 1.5, 1.5, 0.45); self.whoosh(c - 0.05, 0.9, 0.5)
        # 해결: 밝은 화음 + 반짝이 + 오르골
        self.boom(resolve, 0.8)
        t = np.arange(int(5.5 * SR)) / SR
        env = np.minimum(1, t / 0.15) * np.minimum(1, (5.5 - t) / 1.5)
        pad = sum(np.sin(2 * np.pi * f * t) for f in (261.6, 329.6, 392.0, 523.3)) * env * 0.07
        self.add(resolve + 0.1, pad.astype(np.float32))
        self.sparkle(resolve + 0.2, (784, 988, 1175, 1568, 1976, 2349), 0.22)
        self.music(dur=dur - resolve - 1.0, g=0.12, mood="happy", shift=0, t0_start=resolve + 1.0)

    def whoosh(self, t0, d=1.0, g=0.35):
        n = int(d * SR); nz = self.rng.standard_normal(n).astype(np.float32)
        k = np.convolve(nz, np.ones(40) / 40, "same")                 # 낮은 쪽 위주의 바람 소리
        env = np.sin(np.linspace(0, np.pi, n)) ** 2
        self.add(t0, k * env * g)

    def sparkle(self, t0, notes=(523, 659, 784, 1047, 1319, 1568), gap=0.4):
        for k, f in enumerate(notes):
            self.add(t0 + k * gap, self.tone(f, 0.6, 0.22, 4))

    def voice(self, t0, text, voice="af_heart", speed=0.95, kid=1.0):
        """kid>1: 음높이·음색을 올려 어린이 목소리처럼 만든다(생성 속도를 낮춰 두었다가 빠르게 재생 → 길이는 그대로)."""
        if self.kokoro is None:
            from kokoro_onnx import Kokoro
            self.kokoro = Kokoro(f"{MODEL}/m.onnx", f"{MODEL}/v.bin")
        s, sr = self.kokoro.create(text, voice=voice, speed=speed / kid, lang="en-us")
        n = int(len(s) * SR / sr / kid)
        s = np.interp(np.linspace(0, len(s) - 1, n), np.arange(len(s)), s).astype(np.float32)
        self.add(t0, s, g=1.0)
        return len(s) / SR

    def save(self, path, drive=1.0):
        a = self.a
        if drive > 1:                                                # 소프트 리미터: 평균 음량을 키우고 피크는 눌러 줌
            a = np.tanh(a * drive) / np.tanh(drive)
        a = a / max(1.0, float(np.abs(a).max()) / 0.9)     # 클리핑 방지
        with wave.open(path, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((a * 30000).astype(np.int16).tobytes())


def writer(out, wav):
    return subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                             "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                             "-c:a", "aac", "-b:a", "128k", "-shortest", out], stdin=subprocess.PIPE)


def end_card(im, t, t0, sub="Friends. World. Stars.", title="Kapi's World Trip"):
    u = ease((t - t0) / 0.3)
    im = Image.blend(im, Image.new("RGB", (W, H), (20, 25, 70)), 0.88 * u)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT, 118)
    d.text((W // 2, 800), title, font=f, fill=YELLOW, anchor="mm", stroke_width=6, stroke_fill=WHITE)
    f2 = ImageFont.truetype(FONT, 84)
    d.text((W // 2, 980), sub, font=f2, fill=WHITE, anchor="mm", stroke_width=5, stroke_fill=NAVY)
    return im


# ---------------------------------------------------------------- 카피 편 (실제 카피바라 → 그림책 카피)
def make_kapi(folder):
    cap_img = Image.open(f"{folder}/scene_capybara.png").convert("RGB")
    gal_img = Image.open(f"{folder}/scene_galaxy.png").convert("RGB")
    box = (760, 1170)
    pos = (160, 500)
    line = line_layer(f"{folder}/kapi_line.png", box)
    color = cutout(f"{folder}/kapi_color.png", box[1])
    bg = page_bg()
    bgn = np.array(bg).astype(np.float32)
    h, w = line.shape
    page_line = bgn[pos[1]:pos[1] + h, pos[0]:pos[0] + w] * line[..., None]
    col_on_page = Image.new("RGB", (W, H))
    col_on_page.paste(bg)
    cx = pos[0] + (w - color.width) // 2
    # 컬러 캐릭터를 선화 위치에 맞춘 레이어(RGB, 종이 위)
    layer = Image.new("RGB", (w, h), (255, 255, 255))
    layer.paste(color, ((w - color.width) // 2, 0), color)
    layer = np.array(layer).astype(np.float32)

    m = Mix()
    m.music()
    V = [(0.5, "The calmest animal on Earth."), (3.8, "Everyone rests on his back."), (7.2, "But he dreams of the world."),
         (10.6, "Too far for a capybara?"), (14.8, "A pencil draws his wish."), (18.3, "But no color yet."),
         (22.3, "I am Kapi!"), (24.8, "Friends. The world."), (27.0, "And one day… the stars!")]
    for t0, s in V:
        m.voice(t0, s)
    m.scratch(15.0); m.sparkle(19.9); m.click(22.0)
    wav = f"{folder}/_a.wav"
    m.save(wav)
    out = f"{folder}/kapi_origin_30s_en.mp4"
    p = writer(out, wav)
    yy = np.arange(h)[:, None]
    xx = np.arange(w)[None, :]
    wob = np.sin(xx / 38.0) * 22
    for fi in range(FPS * DUR):
        t = fi / FPS
        if t < 14.6:
            im = cover(cap_img, 1.12 + 0.10 * (t / 14.6), 0.5 - 0.12 * math.sin(t / 14.6 * math.pi), 0.55)
            dusk = ease((t - 7.0) / 6.0)
            if dusk > 0:
                im = ImageEnhance.Brightness(im).enhance(1 - 0.45 * dusk)
                im = Image.blend(im, Image.new("RGB", (W, H), (60, 70, 140)), 0.28 * dusk)
            caption(im, ["The calmest", "animal on Earth"], t, 0.4, 3.5, YELLOW)
            caption(im, ["Everyone rests", "on his back"], t, 3.7, 7.0, WHITE)
            caption(im, ["But he dreams", "of the world"], t, 7.2, 10.4, WHITE)
            caption(im, ["Too far for", "a capybara?"], t, 10.6, 14.6, (255, 150, 160))
        elif t < 19.8:
            cv = bgn.copy()
            prog = ease((t - 15.0) / 3.0)
            front = prog * (h + 120) - 60
            vis = ((yy + wob * 0.6) < front).astype(np.float32)
            cv[pos[1]:pos[1] + h, pos[0]:pos[0] + w] = np.where(vis[..., None] > 0, page_line, cv[pos[1]:pos[1] + h, pos[0]:pos[0] + w])
            im = Image.fromarray(cv.astype(np.uint8))
            fade = ease((t - 14.6) / 0.5)
            if fade < 1:
                prev = ImageEnhance.Brightness(cover(cap_img, 1.22, 0.38, 0.55)).enhance(0.55)
                im = Image.blend(prev, im, fade)
            d = ImageDraw.Draw(im)
            if t < 18.2:
                pencil(d, pos[0] + 200 + 300 * math.sin(t * 6), pos[1] + int(front) + 30, 0.6)
                caption(im, ["A pencil draws", "his wish"], t, 14.7, 18.2, YELLOW, y=250)
            else:
                caption(im, ["But no", "color yet"], t, 18.2, 19.8, RED)
        elif t < 24.3:
            cv = bgn.copy()
            cprog = ease((t - 19.9) / 2.0)
            front = h - (cprog * (h + 100) - 20)
            mask = (yy > front + wob * 0.8).astype(np.float32)
            if t < 22.0:
                cv[pos[1]:pos[1] + h, pos[0]:pos[0] + w] = page_line * (1 - mask[..., None]) + layer * mask[..., None]
                im = Image.fromarray(cv.astype(np.uint8))
                d = ImageDraw.Draw(im)
                if cprog < 1 and 0 < front < h + 50:
                    for k in range(7):
                        star(d, pos[0] + 60 + k * 110 + 20 * math.sin(t * 5 + k), pos[1] + front + 15 * math.sin(t * 7 + k * 2),
                             24 + 8 * math.sin(t * 9 + k), YELLOW)
                caption(im, ["Color!", ""] if False else ["Color gives", "him life"], t, 19.9, 22.0, (150, 255, 190))
            else:
                s = 1 + 0.05 * math.sin((t - 22.0) * 9) * math.exp(-(t - 22.0) * 0.5)
                im = bg.copy()
                spr = color.resize((int(color.width * s), int(color.height * s)), Image.LANCZOS)
                paste_rgba(im, spr, pos[0] + w // 2 - spr.width // 2, pos[1] + h - spr.height)
                if t < 22.2:
                    im = Image.blend(im, Image.new("RGB", (W, H), WHITE), 1 - (t - 22.0) / 0.2)
                caption(im, ["I am", "Kapi!"], t, 22.3, 24.3, YELLOW)
        else:
            tt = t - 24.3
            im = cover(gal_img, 1.30 - 0.18 * ease(tt / 5.7), 0.30, 0.62 - 0.1 * ease(tt / 5.7))
            if t < 24.9:
                im = Image.blend(bg.copy(), im, ease((t - 24.3) / 0.6))
            caption(im, ["Friends.", "The world."], t, 24.8, 26.9, YELLOW)
            caption(im, ["And one day…", "the stars!"], t, 27.0, 28.8, YELLOW)
            if t >= 28.8:
                im = end_card(im, t, 28.8)
        p.stdin.write(np.array(im.convert("RGB")).tobytes())
    p.stdin.close(); p.wait(); os.remove(wav)
    print("완료:", out)


# ---------------------------------------------------------------- 친구 편 (코코~로스티)
def make_friend(folder):
    cfg = json.load(open(f"{folder}/config.json"))
    base = os.path.dirname(os.path.abspath(f"{folder}/config.json"))
    P = lambda k: os.path.join(base, cfg[k])
    origin = Image.open(P("origin")).convert("RGB")
    group = Image.open(P("group")).convert("RGB")
    box = (760, 1170)
    pos = (160, 500)
    line = line_layer(P("line"), box)
    fr = cutout(P("color"), box[1])
    kp = cutout(P("kapi"), 900)
    bg = page_bg()
    bgn = np.array(bg).astype(np.float32)
    h, w = line.shape
    page_line = bgn[pos[1]:pos[1] + h, pos[0]:pos[0] + w] * line[..., None]
    layer = Image.new("RGB", (w, h), (255, 255, 255))
    layer.paste(fr, ((w - fr.width) // 2, 0), fr)
    layer = np.array(layer).astype(np.float32)
    name = cfg["name"]
    T = cfg["t"]       # 타이밍 사전
    m = Mix()
    m.music()
    for key in ("hook", "s1", "s2", "c", "appear", "name", "together", "group"):
        m.voice(T[key], " ".join(cfg["v"][key]) if isinstance(cfg["v"][key], list) else cfg["v"][key])
    m.click(T["click"]); m.scratch(T["click"] + 0.5, 8); m.sparkle(T["color"])
    wav = f"{folder}/_a.wav"
    m.save(wav)
    out = f"{folder}/{name.lower()}_birth_30s_en.mp4"
    p = writer(out, wav)
    yy = np.arange(h)[:, None]
    xx = np.arange(w)[None, :]
    wob = np.sin(xx / 38.0) * 22
    random.seed(1)
    for fi in range(FPS * DUR):
        t = fi / FPS
        if t < T["click"]:                                  # 후크 → 셋업 → 갈등(어두워지고 카피가 다가옴)
            im = cover(origin, 1.08 + 0.10 * (t / T["click"]), 0.5, 0.55)
            dusk = ease((t - T["c"]) / 2.5)
            if dusk > 0:
                im = ImageEnhance.Brightness(im).enhance(1 - 0.35 * dusk)
            for k, (a, b) in (("hook", (T["hook"], T["s1"])), ("s1", (T["s1"], T["s2"])), ("s2", (T["s2"], T["c"]))):
                caption(im, cfg["cap"][k], t, a, b - 0.1, cfg["col"].get(k, YELLOW) if isinstance(cfg.get("col"), dict) else YELLOW)
            caption(im, cfg["cap"]["c"], t, T["c"], T["click"], (255, 150, 160))
            if t > T["c"] + 0.6:                            # 카피가 걸어 들어옴
                u = ease((t - T["c"] - 0.6) / 1.6)
                bob = int(12 * math.sin(t * 8))
                paste_rgba(im, kp.resize((int(kp.width * 0.55), int(kp.height * 0.55)), Image.LANCZOS),
                           W - 20 - 430 * u, H - 160 - int(kp.height * 0.55) + bob)
        elif t < T["color"]:                                # 찰칵 → 선화로 친구 등장
            cv = bgn.copy()
            prog = ease((t - T["click"] - 0.3) / 3.0)
            front = prog * (h + 120) - 60
            vis = ((yy + wob * 0.6) < front).astype(np.float32)
            cv[pos[1]:pos[1] + h, pos[0]:pos[0] + w] = np.where(vis[..., None] > 0, page_line, cv[pos[1]:pos[1] + h, pos[0]:pos[0] + w])
            im = Image.fromarray(cv.astype(np.uint8))
            d = ImageDraw.Draw(im)
            if prog < 1:
                pencil(d, pos[0] + 200 + 300 * math.sin(t * 6), pos[1] + int(front) + 30, 0.6)
            caption(im, cfg["cap"]["appear"], t, T["click"] + 0.3, T["color"], YELLOW)
            if t < T["click"] + 0.25:
                im = Image.blend(im, Image.new("RGB", (W, H), WHITE), 1 - (t - T["click"]) / 0.25)
        elif t < T["together"]:                             # 색칠 → 이름
            cprog = ease((t - T["color"]) / 2.0)
            if t < T["color"] + 2.2:
                front = h - (cprog * (h + 100) - 20)
                mask = (yy > front + wob * 0.8).astype(np.float32)
                cv = bgn.copy()
                cv[pos[1]:pos[1] + h, pos[0]:pos[0] + w] = page_line * (1 - mask[..., None]) + layer * mask[..., None]
                im = Image.fromarray(cv.astype(np.uint8))
                d = ImageDraw.Draw(im)
                if cprog < 1 and 0 < front < h + 50:
                    for k in range(7):
                        star(d, pos[0] + 60 + k * 110 + 20 * math.sin(t * 5 + k), pos[1] + front + 15 * math.sin(t * 7 + k * 2),
                             24 + 8 * math.sin(t * 9 + k), YELLOW)
            else:
                s = 1 + 0.05 * math.sin((t - T["name"]) * 9) * math.exp(-max(0, t - T["name"]) * 0.5)
                im = bg.copy()
                spr = fr.resize((int(fr.width * s), int(fr.height * s)), Image.LANCZOS)
                paste_rgba(im, spr, pos[0] + w // 2 - spr.width // 2, pos[1] + h - spr.height)
            caption(im, cfg["cap"]["name"], t, T["name"], T["together"], YELLOW)
        elif t < T["group"]:                                # 카피와 함께 (믿음)
            im = bg.copy()
            b1 = 1 + 0.03 * math.sin((t - T["together"]) * 6)
            s1 = fr.resize((int(fr.width * 0.78 * b1), int(fr.height * 0.78 * b1)), Image.LANCZOS)
            s2 = kp.resize((int(kp.width * 0.78), int(kp.height * 0.78)), Image.LANCZOS)
            paste_rgba(im, s2, 90, 1700 - s2.height - int(8 * math.sin(t * 7)))
            paste_rgba(im, s1, W - 90 - s1.width, 1700 - s1.height - int(8 * math.sin(t * 7 + 1)))
            d = ImageDraw.Draw(im)
            for k in range(4):
                star(d, 540 + 200 * math.cos(t * 2 + k * 1.6), 1050 + 120 * math.sin(t * 2.4 + k * 1.6), 22, YELLOW)
            caption(im, cfg["cap"]["together"], t, T["together"], T["group"], (150, 255, 190))
        else:                                               # 모두 함께 → 엔딩 카드
            tt = t - T["group"]
            im = cover(group, 1.15 - 0.10 * ease(tt / 3.0), 0.5, 0.5)
            if tt < 0.5:
                im = Image.blend(bg.copy(), im, ease(tt / 0.5))
            caption(im, cfg["cap"]["group"], t, T["group"] + 0.2, T["end"], YELLOW)
            if t >= T["end"]:
                im = end_card(im, t, T["end"])
        p.stdin.write(np.array(im.convert("RGB")).tobytes())
    p.stdin.close(); p.wait(); os.remove(wav)
    print("완료:", out)


# ---------------------------------------------------------------- 여행 편 (뽀로로식: 그 나라의 작은 사건 → 함께 해결)
def make_travel(folder):
    cfg = json.load(open(f"{folder}/config.json"))
    base = os.path.dirname(os.path.abspath(f"{folder}/config.json"))
    sc = cfg["scenes"]
    imgs = [Image.open(os.path.join(base, x["img"])).convert("RGB") for x in sc]
    m = Mix()
    mu = cfg.get("music", {})
    m.music(mood=mu.get("mood", "happy"), shift=mu.get("shift", 0))
    for x in sc:
        m.voice(x["t0"] + 0.35, x["v"])
        if x.get("sfx") == "whoosh":
            m.whoosh(x["t0"] - 0.1)
        if x.get("sfx") == "sparkle":
            m.sparkle(x["t0"] + 0.3)
    wav = f"{folder}/_a.wav"
    m.save(wav)
    out = f"{folder}/{cfg['name']}_travel_30s_en.mp4"
    p = writer(out, wav)
    end = cfg["end"]
    XF = 0.45
    random.seed(3)
    def frame(i, t):
        x = sc[i]
        u = (t - x["t0"]) / (x["t1"] - x["t0"])
        fx = x.get("fx", "zoom_in")
        z, pan, ty = 1.06, 0.5, 0.5
        if fx == "zoom_in": z = 1.04 + 0.12 * u
        elif fx == "zoom_out": z = 1.16 - 0.12 * u
        elif fx == "pan_left": z = 1.14; pan = 0.85 - 0.7 * u
        elif fx == "pan_right": z = 1.14; pan = 0.15 + 0.7 * u
        elif fx == "shake": z = 1.10 + 0.04 * u
        im = cover(imgs[i], z, pan, ty)
        if fx == "shake" and u < 0.4:
            dx, dy = int(14 * math.sin(t * 55)), int(10 * math.cos(t * 47))
            im = ImageChops.offset(im, dx, dy)
        caption(im, x["cap"], t, x["t0"] + 0.15, x["t1"] - 0.1, YELLOW if i % 2 == 0 else (255, 190, 215), y=x.get("cy", 250))
        return im
    for fi in range(FPS * DUR):
        t = fi / FPS
        i = max(k for k, x in enumerate(sc) if x["t0"] <= t) if t >= sc[0]["t0"] else 0
        im = frame(i, t)
        if i > 0 and t < sc[i]["t0"] + XF:                       # 장면 전환: 교차 페이드
            im = Image.blend(frame(i - 1, t), im, ease((t - sc[i]["t0"]) / XF))
        if t >= end:
            im = end_card(im, t, end, cfg.get("sub", "Friends. World. Stars."), cfg.get("title", "Kapi's World Trip"))
        p.stdin.write(np.array(im.convert("RGB")).tobytes())
    p.stdin.close(); p.wait(); os.remove(wav)
    print("완료:", out)


# ---------------------------------------------------------------- 액션 편 (음성·자막 없이 움직임과 소리만)
def make_action(cfg_path):
    cfg = json.load(open(cfg_path))
    base = os.path.dirname(os.path.abspath(cfg_path))
    sc = cfg["scenes"]
    imgs = {x["img"]: Image.open(os.path.join(base, x["img"])).convert("RGB") for x in sc}
    cuts = [x["t0"] for x in sc[1:] if x.get("boom", True)]
    m = Mix()
    m.action_music(cuts, cfg["resolve"])
    wav = os.path.join(base, "_a.wav")
    m.save(wav, drive=3.0)
    out = os.path.join(base, cfg["name"] + ".mp4")
    p = writer(out, wav)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    rad = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    vmask = np.clip((rad - 0.55) / 0.9, 0, 1) ** 1.6
    cache = {}

    def crop(img, z, pan, ty, dx, dy):
        key = (id(img), round(z, 3))
        if key not in cache:
            if len(cache) > 6: cache.clear()
            s_ = H / img.height * z
            cache[key] = img.resize((max(W, int(img.width * s_)), int(img.height * s_)), Image.BILINEAR)
        im = cache[key]
        x = int(np.clip((im.width - W) * pan + dx, 0, im.width - W))
        y = int(np.clip((im.height - H) * ty + dy, 0, im.height - H))
        return im.crop((x, y, x + W, y + H))

    def lines_overlay(t, alpha=0.5):
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        rr = random.Random(int(t * 12))
        for _ in range(46):
            a = rr.uniform(0, 2 * math.pi); w_ = rr.uniform(0.008, 0.03)
            r0 = rr.uniform(780, 980); r1 = 1500
            cx, cy = W / 2, H / 2
            d.polygon([(cx + r0 * math.cos(a - w_), cy + r0 * math.sin(a - w_)), (cx + r1 * math.cos(a), cy + r1 * math.sin(a)),
                       (cx + r0 * math.cos(a + w_), cy + r0 * math.sin(a + w_))], fill=(255, 255, 255, int(255 * alpha)))
        return ov

    def frame(i, t):
        x = sc[i]
        u = np.clip((t - x["t0"]) / (x["t1"] - x["t0"]), 0, 1)
        e = ease(u) if x.get("ease", True) else u
        z = x["z0"] + (x["z1"] - x["z0"]) * e
        pan = x["p0"] + (x["p1"] - x["p0"]) * e
        ty = x.get("y0", 0.5) + (x.get("y1", x.get("y0", 0.5)) - x.get("y0", 0.5)) * e
        sk = x.get("sk", 0) * math.exp(-(t - x["t0"]) * x.get("skd", 2.5))
        dx = int(sk * math.sin(t * 61)); dy = int(sk * 0.7 * math.cos(t * 53))
        im = crop(imgs[x["img"]], z, pan, ty, dx, dy)
        arr = np.array(im).astype(np.float32)
        v = x.get("vig", 0.0) * (1 + 0.15 * math.sin(t * 9))
        if v > 0:
            arr *= (1 - v * vmask)[..., None]
        if x.get("tint"):
            arr = arr * np.array(x["tint"], np.float32)
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
        if x.get("lines"):
            im = Image.alpha_composite(im.convert("RGBA"), lines_overlay(t, x["lines"])).convert("RGB")
        if x.get("stars"):
            d = ImageDraw.Draw(im); rr = random.Random(7)
            for k in range(14):
                sx = rr.uniform(60, W - 60); sp = rr.uniform(0.15, 0.4); ph = rr.uniform(0, 6)
                star(d, sx + 25 * math.sin(t * 2 + ph), ((rr.uniform(0, H) + t * sp * 400) % (H + 80)) - 40, 10 + 8 * math.sin(t * 6 + k), (255, 245, 170))
        return im

    for fi in range(FPS * DUR):
        t = fi / FPS
        i = max(k for k, x in enumerate(sc) if x["t0"] <= t)
        im = frame(i, t)
        x = sc[i]
        if i > 0 and t < x["t0"] + 0.2 and x.get("fade", False):
            im = Image.blend(frame(i - 1, t), im, (t - x["t0"]) / 0.2)
        fl = x.get("flash", 0)
        if fl and t - x["t0"] < 0.22:
            im = Image.blend(im, Image.new("RGB", (W, H), WHITE), fl * (1 - (t - x["t0"]) / 0.22))
        if t > DUR - 0.8:
            im = Image.blend(im, Image.new("RGB", (W, H), (255, 250, 240)), ease((t - (DUR - 0.8)) / 0.8) * 0.0)
        p.stdin.write(np.array(im).tobytes())
    p.stdin.close(); p.wait(); os.remove(wav)
    print("완료:", out)


if __name__ == "__main__":
    kind, folder = sys.argv[1], sys.argv[2]
    {"kapi": make_kapi, "friend": make_friend, "travel": make_travel, "action": make_action}[kind](folder)
