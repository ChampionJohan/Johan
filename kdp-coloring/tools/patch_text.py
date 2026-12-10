"""영상 속 우유팩 글자 '우듀'를 '우유'로 덧씌우는 도구 (원본 장면은 그대로 둔다).

사용: python3 -I tools/patch_text.py cfg.json
cfg: {"src":"base.mp4","out":"fixed.mp4","text":"우유","objs":[
   {"name":"A","t0":2.5,"box":[x0,y0,x1,y1],"t_from":0.8,"t_to":5.2}, ...]}
box: t0 프레임에서 글자(2글자)를 감싸는 대략적 사각형. 글자 위치는 Otsu로 다듬고,
프레임 간 LK 광류 + 아핀 추정으로 따라간다.
"""
import json, os, subprocess, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts", "Jua.ttf")


def read_frames(path):
    cap = cv2.VideoCapture(path)
    fr = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        fr.append(f)
    return fr, cap.get(cv2.CAP_PROP_FPS)


def refine(frame, box):
    x0, y0, x1, y1 = box
    roi = frame[y0:y1, x0:x1]
    g = cv2.GaussianBlur(cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY), (3, 3), 0)
    _, th = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    th = cv2.morphologyEx(th, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    ys, xs = np.nonzero(th)
    return np.stack([xs + x0, ys + y0], 1).astype(np.float32)


def track_step(a, b, face):
    ga = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY)
    gb = cv2.cvtColor(b, cv2.COLOR_BGR2GRAY)
    h, w = ga.shape
    mask = np.zeros_like(ga)
    x0, y0, x1, y1 = [int(v) for v in face]
    mask[max(0, y0):min(h, y1), max(0, x0):min(w, x1)] = 255
    p = cv2.goodFeaturesToTrack(ga, 300, 0.01, 4, mask=mask)
    if p is None or len(p) < 6:
        return None
    q, st, _ = cv2.calcOpticalFlowPyrLK(ga, gb, p, None, winSize=(21, 21), maxLevel=3)
    st = st.reshape(-1).astype(bool)
    if st.sum() < 6:
        return None
    A, _ = cv2.estimateAffine2D(p[st], q[st], method=cv2.RANSAC, ransacReprojThreshold=2.0)
    return A


def apply(A, pts):
    pts = np.asarray(pts, np.float32).reshape(-1, 2)
    return pts @ A[:, :2].T + A[:, 2]


def step(cur, A):
    hull, rect, face = cur
    f2 = apply(A, np.array([[face[0], face[1]], [face[2], face[3]]])).reshape(-1)
    return (apply(A, hull), apply(A, rect), tuple(f2))


def main(cfg_path):
    cfg = json.load(open(cfg_path))
    base = os.path.dirname(os.path.abspath(cfg_path))
    frames, fps = read_frames(os.path.join(base, cfg["src"]))
    H, W = frames[0].shape[:2]
    n = len(frames)
    text = cfg.get("text", "우유")
    font = ImageFont.truetype(FONT, 120)

    tracks = []
    for o in cfg["objs"]:
        i0 = int(round(o["t0"] * fps))
        bx0, by0, bx1, by1 = o["box"]
        if "quad" in o:  # 화면 밖으로 잘린 글자: 직접 지정(좌상,우상,우하,좌하)
            rect = np.array(o["quad"], np.float32)
            hull = rect.copy()
        else:
            pts = refine(frames[i0], o["box"])
            hull = cv2.convexHull(pts).reshape(-1, 2)
            rect = cv2.boxPoints(cv2.minAreaRect(pts))
            rect = order_rect(rect, o.get("dir", "v"))
        cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
        ew, eh = (bx1 - bx0) * 1.2, (by1 - by0) * 0.9
        start = (hull, rect, tuple(o.get("face", (cx - ew, cy - eh, cx + ew, cy + eh))))
        per = {i0: start}
        lo = max(0, int(round(o["t_from"] * fps)))
        hi = min(n - 1, int(round(o["t_to"] * fps)))
        cur = start
        for i in range(i0, hi):
            A = track_step(frames[i], frames[i + 1], cur[2])
            if A is None:
                break
            cur = step(cur, A)
            per[i + 1] = cur
        cur = start
        for i in range(i0, lo, -1):
            A = track_step(frames[i], frames[i - 1], cur[2])
            if A is None:
                break
            cur = step(cur, A)
            per[i - 1] = cur
        tracks.append((o, per))

    out_frames = []
    for i, f in enumerate(frames):
        g = f.copy()
        for o, per in tracks:
            if i not in per:
                continue
            if any(a * fps <= i <= b * fps for a, b in o.get("skip", [])):
                continue
            hull, rect, _ = per[i]
            if hull[:, 0].max() < 0 or hull[:, 0].min() > W or hull[:, 1].max() < 0 or hull[:, 1].min() > H:
                continue
            g = render(g, hull, rect, o.get("text", text), font, o.get("dir", "v"))
        out_frames.append(g)

    tmp = os.path.join(base, "_patched_noaudio.mp4")
    vw = cv2.VideoWriter(tmp, cv2.VideoWriter_fourcc(*"mp4v"), fps, (W, H))
    for g in out_frames:
        vw.write(g)
    vw.release()
    out = os.path.join(base, cfg["out"])
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-i", os.path.join(base, cfg["src"]),
                    "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
                    "-c:a", "copy", "-shortest", out], check=True)
    os.remove(tmp)
    print("saved", out)


def render(img, hull, rect, text, font, direction="v"):
    H, W = img.shape[:2]
    poly = np.zeros((H, W), np.uint8)
    cv2.fillConvexPoly(poly, np.round(hull).astype(np.int32), 255)
    poly = cv2.dilate(poly, np.ones((5, 5), np.uint8))
    sel = poly > 0
    if sel.sum() < 20:
        return img
    lum = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)[sel]
    px = img[sel]
    bg = np.median(px[lum >= np.percentile(lum, 60)], axis=0)
    fg = np.median(px[lum <= np.percentile(lum, 15)], axis=0)
    soft = cv2.GaussianBlur(poly, (5, 5), 0).astype(np.float32)[..., None] / 255.0
    out = img.astype(np.float32) * (1 - soft) + bg.astype(np.float32) * soft
    r = rect
    cw, ch = (100, 240) if direction == "v" else (240, 100)
    can = Image.new("L", (cw, ch), 0)
    d = ImageDraw.Draw(can)
    for k, chn in enumerate(text):
        bb = d.textbbox((0, 0), chn, font=font)
        gw, gh = bb[2] - bb[0], bb[3] - bb[1]
        s = min(cw * (0.9 if direction == "v" else 0.45) / gw, ch * (0.45 if direction == "v" else 0.9) / gh)
        f2 = font.font_variant(size=max(8, int(120 * s)))
        bb = d.textbbox((0, 0), chn, font=f2)
        gw, gh = bb[2] - bb[0], bb[3] - bb[1]
        px_ = cw / 2 if direction == "v" else cw * (0.25 + 0.5 * k)
        py_ = ch * (0.25 + 0.5 * k) if direction == "v" else ch / 2
        d.text((px_ - gw / 2 - bb[0], py_ - gh / 2 - bb[1]), chn,
               font=f2, fill=255, stroke_width=2, stroke_fill=255)
    can = np.array(can)
    src = np.float32([[0, 0], [cw, 0], [cw, ch], [0, ch]])
    M = cv2.getPerspectiveTransform(src, r.astype(np.float32))
    a = cv2.warpPerspective(can, M, (W, H), flags=cv2.INTER_LINEAR).astype(np.float32) / 255.0
    a = cv2.GaussianBlur(a, (3, 3), 0)[..., None]
    out = out * (1 - a) + fg.astype(np.float32) * a
    return np.clip(out, 0, 255).astype(np.uint8)


def order_rect(rect, direction="v"):
    """rect 4점을 [좌상, 우상, 우하, 좌하] 순서로, 긴 변이 세로가 되게 맞춘다."""
    c = rect.mean(0)
    ang = np.arctan2(rect[:, 1] - c[1], rect[:, 0] - c[0])
    r = rect[np.argsort(ang)]
    s = np.argmin(r[:, 0] + r[:, 1])
    r = np.roll(r, -s, 0)
    longer_first = np.linalg.norm(r[1] - r[0]) > np.linalg.norm(r[2] - r[1])
    if longer_first == (direction == "v"):
        r = np.roll(r, -1, 0)
    return r


if __name__ == "__main__":
    main(sys.argv[1])
