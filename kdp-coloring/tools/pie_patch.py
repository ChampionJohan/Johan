"""바나 영상 후반 선반의 우유팩 앞면을 '파이' 글자 + 초코 마시멜로 파이 그림(오리지널)으로 바꾼다.
정지 카메라 구간(프레임 480~564)에서 중앙값 배경판을 만들어 가려지는 부분(바나 모자 등)은 원본 유지."""
import cv2, numpy as np, subprocess, sys, os
from PIL import Image, ImageDraw, ImageFont
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts", "Jua.ttf")
SRC, OUT = sys.argv[1], sys.argv[2]
A, B = 480, 564
RECTS = [(668, 450, 768, 580), (664, 760, 768, 912)]  # x0,y0,x1,y1

def pie_graphic(w, h):
    S = 6
    im = Image.new("RGB", (w * S, h * S), (246, 242, 226))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT, int(h * S * 0.30))
    d.text((w * S * 0.50, h * S * 0.17), "파이", font=f, fill=(30, 42, 90), anchor="mm", stroke_width=S // 2, stroke_fill=(30, 42, 90))
    cx = w * S * 0.5
    rw = w * S * 0.41
    rh = h * S * 0.045
    def disc(ytop, hgt, col, hi=None):
        o = 5
        oc = (50, 28, 16)
        d.rectangle((cx - rw - o, ytop + rh, cx + rw + o, ytop + hgt - rh), fill=oc)
        d.ellipse((cx - rw - o, ytop + hgt - 2 * rh - o, cx + rw + o, ytop + hgt + o), fill=oc)
        d.ellipse((cx - rw - o, ytop - o, cx + rw + o, ytop + 2 * rh + o), fill=oc)
        d.rectangle((cx - rw, ytop + rh, cx + rw, ytop + hgt - rh), fill=col)
        d.ellipse((cx - rw, ytop + hgt - 2 * rh, cx + rw, ytop + hgt), fill=col)
        d.ellipse((cx - rw, ytop, cx + rw, ytop + 2 * rh), fill=hi or col)
    Y = h * S
    disc(Y * 0.745, Y * 0.135, (74, 40, 24))                 # 아래 쿠키
    disc(Y * 0.665, Y * 0.12, (255, 247, 226), (255, 255, 244))  # 마시멜로 크림
    disc(Y * 0.50, Y * 0.20, (92, 52, 30), (128, 76, 46))    # 위 초코 쿠키
    d.ellipse((cx - rw * 0.55, Y * 0.512, cx - rw * 0.05, Y * 0.545), fill=(165, 112, 78))  # 윤기
    return im.resize((w, h), Image.LANCZOS)

cap = cv2.VideoCapture(SRC)
frames = []
while True:
    ok, f = cap.read()
    if not ok: break
    frames.append(f)
fps = cap.get(cv2.CAP_PROP_FPS)
H, W = frames[0].shape[:2]
stack = np.stack(frames[A:B + 1])
plate = np.median(stack, axis=0).astype(np.uint8)
patched = plate.copy()
for (x0, y0, x1, y1) in RECTS:
    g = np.array(pie_graphic(x1 - x0, y1 - y0))[:, :, ::-1]
    m = np.zeros((y1 - y0, x1 - x0), np.float32)
    cv2.rectangle(m, (3, 3), (x1 - x0 - 4, y1 - y0 - 4), 1.0, -1)
    m = cv2.GaussianBlur(m, (7, 7), 0)[..., None]
    roi = patched[y0:y1, x0:x1].astype(np.float32)
    patched[y0:y1, x0:x1] = (roi * (1 - m) + g.astype(np.float32) * m).astype(np.uint8)
out = []
for i, f in enumerate(frames):
    if A <= i <= B:
        diff = np.abs(f.astype(np.int16) - plate.astype(np.int16)).max(axis=2)
        occ = (diff > 30).astype(np.uint8) * 255
        occ = cv2.morphologyEx(occ, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
        occ = cv2.dilate(occ, np.ones((7, 7), np.uint8))
        occ = cv2.GaussianBlur(occ, (5, 5), 0).astype(np.float32)[..., None] / 255.0
        g = f.astype(np.float32)
        full = patched.astype(np.float32)
        region = np.zeros((H, W, 1), np.float32)
        for (x0, y0, x1, y1) in RECTS:
            region[y0:y1, x0:x1] = 1.0
        region = cv2.GaussianBlur(region, (3, 3), 0)[..., None] if region.ndim == 3 and False else region
        w = region * (1 - occ)
        f = (g * (1 - w) + full * w).astype(np.uint8)
    out.append(f)
tmp = OUT + ".tmp.mp4"
vw = cv2.VideoWriter(tmp, cv2.VideoWriter_fourcc(*"mp4v"), fps, (W, H))
for f in out: vw.write(f)
vw.release()
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-i", SRC, "-map", "0:v", "-map", "1:a", "-c:v", "libx264",
                "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "copy", "-shortest", OUT], check=True)
os.remove(tmp)
cv2.imwrite(OUT + ".plate.png", patched)
print("saved", OUT)
