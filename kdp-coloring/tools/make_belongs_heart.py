#!/usr/bin/env python3
"""소유자 쪽 그림(characters/belongs.png)을 꽃 하트 버전으로 다시 짠다 → characters/belongs_heart.png

- 가운데 꽃 화환을 지우고, 친구 7명을 중심에서 바깥으로 벌려 간격을 넓힌다.
- 가운데에는 꽃으로 이은 큰 하트를 그린다(안쪽은 비움: 'This Book Belongs To' + 이름 2줄은 build_interior.py 가 쓴다).
사용: python3 tools/make_belongs_heart.py [spread]
"""
import json
import math
import os
import sys

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "characters", "belongs.png")
OUT = os.path.join(ROOT, "characters", "belongs_heart.png")
META = os.path.join(ROOT, "characters", "belongs_heart.json")
C0 = (628, 640)        # 원래 화환 중심
ERASE_R = 240          # 이 반지름 안(화환)은 지운다
# 캐릭터 7명의 대략 몸 중심(원본 1264px 좌표): 카피, 페피, 코코, 오른쪽, 오른쪽 아래, 왼쪽 아래, 왼쪽
ANCHORS = [(290, 340), (630, 250), (940, 340), (1110, 690), (860, 1010), (380, 1000), (150, 660)]
OUT_PX = 2250          # 7.5" @300DPI


def flower(r, lw):
    """꽃잎 6장 + 가운데 원(선 그림). 흰 바탕을 채워 겹치면 위의 꽃이 아래를 가린다."""
    s = int(2 * r + 4 * lw)
    ink = np.zeros((s, s), np.uint8)    # 255 = 검은 선
    fill = np.zeros((s, s), np.uint8)   # 255 = 꽃이 덮는 자리
    c = s / 2
    pr = r * 0.42
    pc = [(c + (r - pr) * math.cos(a), c + (r - pr) * math.sin(a)) for a in [k * math.pi / 3 + math.pi / 6 for k in range(6)]]
    for x, y in pc:
        cv2.circle(fill, (int(x), int(y)), int(pr + lw / 2), 255, -1, cv2.LINE_AA)
    cv2.circle(fill, (int(c), int(c)), int(r - pr), 255, -1, cv2.LINE_AA)
    # 바깥 테두리 = fill 의 가장자리
    er = cv2.erode(fill, np.ones((lw, lw), np.uint8))
    ink = cv2.subtract(fill, er)
    # 가운데 원
    cv2.circle(ink, (int(c), int(c)), int(r * 0.30), 255, lw, cv2.LINE_AA)
    return ink, fill


def heart_pts(n):
    t = np.linspace(0, 2 * math.pi, 4000, endpoint=False)
    x = 16 * np.sin(t) ** 3
    y = -(13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t))
    d = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
    tot = d[-1] + math.hypot(x[0] - x[-1], y[0] - y[-1])
    idx = [int(np.searchsorted(d, k * tot / n)) % len(t) for k in range(n)]
    return [(x[i], y[i]) for i in idx]


def main():
    spread = float(sys.argv[1]) if len(sys.argv) > 1 else 1.32
    g = cv2.imread(SRC, cv2.IMREAD_GRAYSCALE)
    h, w = g.shape
    yy, xx = np.mgrid[0:h, 0:w]
    g = g.copy()
    rad0 = np.hypot(xx - C0[0], yy - C0[1])
    up = np.abs(np.arctan2(yy - C0[1], xx - C0[0]) + math.pi / 2) < 0.30   # 페피 발 쪽은 덜 지운다
    g[(rad0 < ERASE_R) | ((rad0 < 272) & ~up)] = 255
    # 캐릭터 나누기(워터셰드): 선을 메운 실루엣에서 캐릭터마다 씨앗을 두고 영역을 키운다.
    # 맞닿은 두 캐릭터도 가장 잘록한 곳에서 갈라진다.
    rad = rad0
    ink = (g < 200).astype(np.uint8)
    n, comp, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(ink, np.ones((5, 5), np.uint8)))
    for k in range(1, n):                       # 화환 찌꺼기(가운데 가까운 작은 조각) 지우기
        m = comp == k
        if rad[m].max() < 300:
            g[m] = 255
            ink[m] = 0
    sil = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    ff = sil.copy() * 255
    cv2.floodFill(ff, np.zeros((h + 2, w + 2), np.uint8), (0, 0), 128)
    sil = (ff != 128).astype(np.uint8)          # 구멍 메운 실루엣
    dist = cv2.distanceTransform(sil, cv2.DIST_L2, 5)
    mk = np.zeros((h, w), np.int32)
    mk[cv2.erode(1 - sil, np.ones((5, 5), np.uint8)) > 0] = len(ANCHORS) + 1   # 바탕
    for i, (x, y) in enumerate(ANCHORS):
        cv2.circle(mk, (x, y), 35, i + 1, -1)
    topo = (255 - cv2.normalize(dist, None, 0, 255, cv2.NORM_MINMAX)).astype(np.uint8)
    cv2.watershed(cv2.cvtColor(topo, cv2.COLOR_GRAY2BGR), mk)
    # 바탕·경계로 잡힌 선 화소는 가장 가까운 캐릭터 영역에 붙인다
    good = (mk >= 1) & (mk <= len(ANCHORS))
    _, near = cv2.distanceTransformWithLabels((~good).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(good)
    lut = np.zeros(near.max() + 1, int)
    lut[near[ys, xs]] = mk[ys, xs]
    lab = np.where(good, mk, lut[near]) - 1
    lab[g >= 250] = -1
    N = int(w * spread) + 120
    canvas = np.full((N, N), 255, np.uint8)
    oc = (N / 2, N / 2)
    inner = 1e9
    for i, (cx, cy) in enumerate(ANCHORS):
        m = (lab == i)
        dx = int(round((cx - C0[0]) * (spread - 1) + oc[0] - C0[0]))   # 정수 이동(반올림 줄무늬 방지)
        dy = int(round((cy - C0[1]) * (spread - 1) + oc[1] - C0[1]))
        ys, xs = np.nonzero(m)
        tx, ty = xs + dx, ys + dy
        ok = (tx >= 0) & (tx < N) & (ty >= 0) & (ty < N)
        canvas[ty[ok], tx[ok]] = np.minimum(canvas[ty[ok], tx[ok]], g[ys[ok], xs[ok]])
        d = np.hypot(tx[ok] - oc[0], ty[ok] - oc[1])
        dk = d[g[ys[ok], xs[ok]] < 170]
        inner = min(inner, np.percentile(dk, 0.5))
    # 꽃 하트: 들고 있는 꽃들 안쪽에 들어가는 크기
    R = inner * 1.0                      # 하트 바깥 반지름 정도(가장 안쪽 선보다 안)
    sc = R / 17.5
    hy = oc[1] + 0.6 * sc                 # 하트 시각 중심 보정
    pts = heart_pts(20)
    fl_r = int(R * 0.16)
    lw = 6
    for k, (x, y) in enumerate(pts):
        if k == 0:      # 하트 위쪽 오목한 곳의 꽃은 빼서 글자 자리를 넓힌다
            continue
        r = fl_r if k % 2 == 0 else int(fl_r * 0.82)
        fi, ff = flower(r, lw)
        s = fi.shape[0]
        x0, y0 = int(oc[0] + x * sc - s / 2), int(hy + y * sc - s / 2)
        reg = canvas[y0:y0 + s, x0:x0 + s]
        reg[ff > 0] = 255
        reg[:] = np.minimum(reg, 255 - fi)
    # 빈 테두리를 잘라 그림을 크게(하트가 가운데 오도록 중심 기준 정사각)
    ys, xs = np.nonzero(canvas < 200)
    half = int(max(oc[0] - xs.min(), xs.max() - oc[0], oc[1] - ys.min(), ys.max() - oc[1]) + 12)
    x0, y0 = int(oc[0]) - half, int(oc[1]) - half
    canvas = canvas[y0:y0 + 2 * half, x0:x0 + 2 * half]
    hy -= y0
    oc = (oc[0] - x0, oc[1] - y0)
    N = 2 * half
    out = cv2.resize(canvas, (OUT_PX, OUT_PX), interpolation=cv2.INTER_AREA)
    cv2.imwrite(OUT, out)
    # 하트 안쪽 글 상자(그림 크기 대비 비율, 위쪽 기준)
    f = 1 / N
    meta = {"cx": oc[0] * f, "cy": hy * f, "sc": sc * f, "flower_r": fl_r * f}
    json.dump(meta, open(META, "w"), indent=1)
    print("저장:", OUT, meta)


if __name__ == "__main__":
    main()
