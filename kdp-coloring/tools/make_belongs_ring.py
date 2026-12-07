#!/usr/bin/env python3
"""소유자 쪽 그림: 원래 캐릭터(characters/intro.png 'Meet the Friends')를 그대로 잘라
가운데 큰 하트 테두리 둘레에 같은 간격으로 세우고, 머리 위에 하트를 하나씩 그린다.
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
from make_belongs_heart import paste_heart  # noqa: E402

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
    ("Panny", (800, 700, 1235, 1168)),
    ("Rami", (440, 700, 802, 1168)),
    ("Jjinny", (70, 700, 442, 1168)),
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
    # 가운데 하트 테두리: 위쪽 오목한 곳이 얕은 둥근 하트((x²+y²-1)³ = x²y³).
    # 두 줄 선 사이 띠(색칠 칸)에 작은 하트를 같은 간격으로 — 끊기는 곳 없이 이어진다
    R = inner * 0.97                            # 하트 폭의 절반 정도
    band = int(R * 0.13)
    q = 2
    yy, xx = np.mgrid[0:S * q, 0:S * q] / q
    u = R / 1.14                                # 곡선 1단위 = u 픽셀 (곡선 폭 ±1.14, 높이 -1~1.24)
    cy0 = oc + 55 + 0.12 * u                    # 곡선 원점(위아래 가운데 보정)
    X = (xx - oc) / u
    Y = -(yy - cy0) / u
    outer = (((X ** 2 + Y ** 2 - 1) ** 3 - X ** 2 * Y ** 3) <= 0).astype(np.uint8)
    inner_m = cv2.erode(outer, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * band * q + 1,) * 2))
    lw = 8 * q
    ink = cv2.subtract(outer, cv2.erode(outer, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (lw, lw))))
    ink |= cv2.subtract(inner_m, cv2.erode(inner_m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (lw, lw))))
    ink = cv2.resize(ink * 255, (S, S), interpolation=cv2.INTER_AREA)
    canvas[:] = np.minimum(canvas, 255 - ink)
    # 띠 가운데 선을 따라 작은 하트
    mid = cv2.erode(outer, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (band * q + 1,) * 2))
    cs, _ = cv2.findContours(mid, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cpts = max(cs, key=len)[:, 0, :] / q
    seg = np.r_[0, np.cumsum(np.hypot(*np.diff(cpts, axis=0).T))]
    nh = int(seg[-1] // (band * 1.45))
    for j in range(nh):
        i = int(np.searchsorted(seg, j * seg[-1] / nh))
        paste_heart(canvas, cpts[i][0], cpts[i][1] + 3, int(band * 0.78), 5)
    # 글자·이름 줄 자리: 안쪽 영역의 줄마다 왼쪽·오른쪽 끝(그림 크기 대비)
    im_small = cv2.resize(inner_m * 255, (S, S), interpolation=cv2.INTER_AREA) > 127
    rows = []
    for y in range(0, S, 4):
        xs_ = np.nonzero(im_small[y])[0]
        if len(xs_):
            rows.append([y / S, xs_.min() / S, xs_.max() / S])
    ys, xs = np.nonzero(canvas < 200)
    print("그림 범위:", xs.min(), ys.min(), xs.max(), ys.max())
    assert xs.min() > 0 and ys.min() > 0 and xs.max() < S - 1 and ys.max() < S - 1, "그림이 가장자리에서 잘립니다"
    cv2.imwrite(OUT, canvas)
    json.dump({"inner_rows": rows}, open(META, "w"))
    print("저장:", OUT)


if __name__ == "__main__":
    main()
