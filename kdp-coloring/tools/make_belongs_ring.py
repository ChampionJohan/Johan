#!/usr/bin/env python3
"""소유자 쪽 그림: 원래 캐릭터(characters/intro.png 'Meet the Friends')를 그대로 잘라
가운데 꽃 하트 둘레에 같은 간격으로 세우고, 머리 위에 하트를 하나씩 그린다.
→ characters/belongs_heart.png + belongs_heart.json (build_interior.py 가 하트 안에 글자·이름 줄을 쓴다)
사용: python3 tools/make_belongs_ring.py
"""
import json
import math
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_belongs_heart import heart_pts, paste_flower, paste_heart  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "characters", "intro.png")
OUT = os.path.join(ROOT, "characters", "belongs_heart.png")
META = os.path.join(ROOT, "characters", "belongs_heart.json")
S = 2250                     # 7.5" @300DPI
# intro.png(1264px)에서 이름 글자 없이 캐릭터만 자르는 상자. 둘레 순서(맨 위부터 시계 방향)
CHARS = [
    ("Kapi", (8, 172, 332, 668)),
    ("Coco", (326, 172, 642, 668)),
    ("Kimmy", (640, 172, 928, 668)),
    ("Bana", (924, 172, 1240, 668)),
    ("Panny", (800, 735, 1235, 1168)),
    ("Rami", (440, 735, 802, 1168)),
    ("Peppy", (70, 735, 442, 1168)),
]
SCALE = 1.02                 # 원본(1264px) 대비 크기(모두 같은 비율)
RING = 0.36                 # 캐릭터 중심이 놓이는 원 반지름(그림 크기 대비)


def cut(g, box):
    """상자 안에서 캐릭터만 남긴다(상자 가장자리에 걸친 이웃 조각·테두리는 버림)."""
    x0, y0, x1, y1 = box
    c = g[y0:y1, x0:x1].copy()
    ink = (c < 200).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(ink, np.ones((7, 7), np.uint8)))
    keep = np.zeros(n, bool)
    H, W = c.shape
    for k in range(1, n):            # 상자 가장자리에 닿은 조각(이웃 캐릭터·이름·테두리)은 버린다
        x, y, w, h = st[k, :4]
        keep[k] = x > 0 and y > 0 and x + w < W and y + h < H
    keep[st[1:, cv2.CC_STAT_AREA].argmax() + 1] = True   # 가장 큰 덩어리 = 캐릭터 몸
    m = keep[lab]
    c[~m] = 255
    ys, xs = np.nonzero(c < 200)
    c = c[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return c


def main():
    g = cv2.imread(SRC, cv2.IMREAD_GRAYSCALE)
    canvas = np.full((S, S), 255, np.uint8)
    oc = S / 2
    tops = []
    inner = 1e9
    for k, (name, box) in enumerate(CHARS):
        c = cut(g, box)
        c = cv2.resize(c, None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_AREA)
        h, w = c.shape
        a = -math.pi / 2 + k * 2 * math.pi / len(CHARS)
        cx, cy = oc + RING * S * math.cos(a), oc + 55 + RING * S * math.sin(a)   # 맨 위 캐릭터 머리 위 하트 자리만큼 아래로
        x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
        reg = canvas[y0:y0 + h, x0:x0 + w]
        reg[:] = np.minimum(reg, c)
        tops.append((cx, y0))
        # 하트 안쪽 크기 계산용: 캐릭터 상자에서 중심에 가장 가까운 점
        px = min(max(oc, x0), x0 + w)
        py = min(max(oc + 55, y0), y0 + h)
        inner = min(inner, math.hypot(px - oc, py - oc - 55))
        print(name, "크기", w, h, "위치", int(cx), int(cy))
    # 머리 위 하트
    for cx, ty in tops:
        paste_heart(canvas, cx, ty - 62, 96, 6)
    # 가운데 꽃 하트
    R = inner * 0.97
    sc = R / 17.5
    hy = oc + 55 + 0.6 * sc
    fl_r = int(R * 0.12)
    t = np.linspace(0, 2 * math.pi, 4000)
    per = np.hypot(np.diff(16 * np.sin(t) ** 3), np.diff(13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t))).sum() * sc
    n = int(per // (2.06 * fl_r))
    placed = []
    for k, (x, y) in enumerate(heart_pts(n)):
        px, py = oc + x * sc, hy + y * sc
        if k == 0 or any(math.hypot(px - qx, py - qy) < 1.75 * fl_r for qx, qy in placed):
            continue                  # 위쪽 오목한 곳·아래 끝에서 꽃이 겹치지 않게
        placed.append((px, py))
        paste_flower(canvas, px, py, fl_r, 6)
    ys, xs = np.nonzero(canvas < 200)
    print("그림 범위:", xs.min(), ys.min(), xs.max(), ys.max())
    assert xs.min() > 0 and ys.min() > 0 and xs.max() < S - 1 and ys.max() < S - 1, "그림이 가장자리에서 잘립니다"
    cv2.imwrite(OUT, canvas)
    json.dump({"cx": 0.5, "cy": hy / S, "sc": sc / S, "flower_r": fl_r / S}, open(META, "w"), indent=1)
    print("저장:", OUT)


if __name__ == "__main__":
    main()
