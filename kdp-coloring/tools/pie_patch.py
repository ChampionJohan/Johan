"""바나 영상 후반 선반의 우유팩 앞면을 '파이' 글자 + 초코 마시멜로 파이 그림(오리지널)으로 바꾼다.
정지 카메라 구간(프레임 480~564)에서 중앙값 배경판을 만들어 가려지는 부분(바나 모자 등)은 원본 유지."""
import cv2, numpy as np, subprocess, sys, os
from PIL import Image, ImageDraw, ImageFont
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts", "Jua.ttf")
SRC, OUT = sys.argv[1], sys.argv[2]
A, B = 480, 564
RECTS = [(646, 384, 772, 583), (636, 680, 772, 916), (0, 436, 120, 586), (528, 680, 632, 914)]  # 우유팩·감료 봉지 자리를 덮는 파이 상자 (x0,y0,x1,y1)

ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pie_art.png")

def pie_graphic(w, h, base):
    """진열대용 파이 상자 앞면 (BGR 이미지, 0~1 모양 마스크)."""
    S = 4
    W2, H2 = w * S, h * S
    red_top, red_bot = np.array([60, 62, 214], np.float32), np.array([44, 40, 176], np.float32)  # BGR
    grad = np.linspace(0, 1, H2, dtype=np.float32)[:, None, None]
    box = (red_top * (1 - grad) + red_bot * grad) * np.ones((H2, W2, 3), np.float32)
    box = box.astype(np.uint8)
    # 뚜껑 띠
    cv2.rectangle(box, (0, 0), (W2, int(H2 * 0.07)), (36, 34, 150), -1)
    cv2.line(box, (0, int(H2 * 0.07)), (W2, int(H2 * 0.07)), (28, 26, 120), S)
    # 크림색 라벨
    lx0, ly0, lx1, ly1 = int(W2 * 0.10), int(H2 * 0.12), int(W2 * 0.90), int(H2 * 0.93)
    lab = np.zeros((H2, W2), np.uint8)
    cv2.rectangle(lab, (lx0 + 30, ly0), (lx1 - 30, ly1), 255, -1)
    cv2.rectangle(lab, (lx0, ly0 + 30), (lx1, ly1 - 30), 255, -1)
    for cx, cy in [(lx0 + 30, ly0 + 30), (lx1 - 30, ly0 + 30), (lx0 + 30, ly1 - 30), (lx1 - 30, ly1 - 30)]:
        cv2.circle(lab, (cx, cy), 30, 255, -1)
    box[lab > 0] = (232, 244, 252)
    # 파이 그림 (흰 배경은 가장자리에서 flood-fill 로 제거)
    art = cv2.imread(ART)
    near = (art.min(axis=2) >= 238).astype(np.uint8)
    ff = near.copy()
    mask = np.zeros((art.shape[0] + 2, art.shape[1] + 2), np.uint8)
    for pt in [(0, 0), (art.shape[1] - 1, 0), (0, art.shape[0] - 1), (art.shape[1] - 1, art.shape[0] - 1)]:
        cv2.floodFill(ff, mask, pt, 2)
    bg = (ff == 2)
    alpha = cv2.GaussianBlur((~bg).astype(np.float32), (5, 5), 0)
    ys, xs = np.nonzero(~bg)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    art, alpha = art[y0:y1 + 1, x0:x1 + 1], alpha[y0:y1 + 1, x0:x1 + 1]
    tw = int((lx1 - lx0) * 0.92)
    th = int(art.shape[0] * tw / art.shape[1])
    art = cv2.resize(art, (tw, th), interpolation=cv2.INTER_AREA)
    alpha = cv2.resize(alpha, (tw, th), interpolation=cv2.INTER_AREA)[..., None]
    ox = (W2 - tw) // 2
    oy = int(H2 * 0.52)
    oy = min(oy, ly1 - th - int(H2 * 0.04))
    reg = box[oy:oy + th, ox:ox + tw].astype(np.float32)
    box[oy:oy + th, ox:ox + tw] = (reg * (1 - alpha) + art.astype(np.float32) * alpha).astype(np.uint8)
    pil = Image.fromarray(box[:, :, ::-1])
    d = ImageDraw.Draw(pil)
    f = ImageFont.truetype(FONT, int(H2 * 0.20))
    navy = (38, 52, 104)
    d.text((W2 * 0.5, H2 * 0.30), "파이", font=f, fill=navy, anchor="mm", stroke_width=S, stroke_fill=navy)
    img = np.array(pil)[:, :, ::-1]
    img = cv2.GaussianBlur(img, (0, 0), 1.4)
    img = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)
    rng = np.random.default_rng(3)
    img = np.clip(img.astype(np.float32) + rng.normal(0, 2.2, img.shape), 0, 255).astype(np.uint8)
    shape = np.zeros((h, w), np.float32)
    r = 9
    cv2.rectangle(shape, (r, 0), (w - 1 - r, h - 1), 1, -1)
    cv2.rectangle(shape, (0, r), (w - 1, h - 1 - r), 1, -1)
    for cx, cy in [(r, r), (w - 1 - r, r), (r, h - 1 - r), (w - 1 - r, h - 1 - r)]:
        cv2.circle(shape, (cx, cy), r, 1, -1)
    shape = cv2.GaussianBlur(shape, (3, 3), 0)
    return img, shape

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
    roi0 = plate[y0:y1, x0:min(x1, W)].reshape(-1, 3)
    base = np.median(roi0[roi0.min(axis=1) >= np.percentile(roi0.min(axis=1), 75)], axis=0)
    base = 0.4 * base + 0.6 * np.array([226, 238, 247])
    g, m = pie_graphic(x1 - x0, y1 - y0, base)
    xe = min(x1, W)
    g, m = g[:, :xe - x0], m[:, :xe - x0]
    m = m[..., None]
    roi = patched[y0:y1, x0:xe].astype(np.float32)
    patched[y0:y1, x0:xe] = (roi * (1 - m) + g.astype(np.float32) * m).astype(np.uint8)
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
            region[y0:y1, x0:min(x1, W)] = 1.0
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
