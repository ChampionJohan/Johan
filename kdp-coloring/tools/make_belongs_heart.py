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
# 캐릭터 7명의 대략 몸 중심(원본 1264px 좌표): 카피, 찌니, 코코, 오른쪽, 오른쪽 아래, 왼쪽 아래, 왼쪽
# 손에 든 꽃 중심(원본 좌표): 카피, 코코, 오른쪽, 오른쪽 아래, 왼쪽 아래, 왼쪽
HELD = [(432, 383, 0), (828, 388, 2), (964, 661, 3), (712, 981, 4), (550, 975, 5), (294, 668, 6)]   # (x, y, 캐릭터 번호)
HELD_R = 54
JJINNY_FLOWER = (631, 289)
# 머리 꼭대기(원본 좌표, 캐릭터 번호 순): 카피, 찌니, 코코, 오른쪽, 오른쪽 아래, 왼쪽 아래, 왼쪽
TOPS = [(300, 135), (630, 18), (920, 145), (1140, 452), (943, 772), (288, 795), (140, 448)]
ANCHORS = [(290, 340), (630, 250), (940, 340), (1110, 690), (860, 1010), (380, 1000), (150, 660)]
# 추가 씨앗(x, y, 캐릭터 번호): 머리·발 등 다른 캐릭터와 닿는 곳
EXTRA_SEEDS = [(130, 560, 6), (180, 550, 6), (280, 500, 0), (130, 820, 6), (300, 270, 0), (310, 500, 0), (950, 260, 2), (920, 500, 2),
               (1090, 560, 3), (1110, 820, 3), (870, 1150, 4), (400, 1160, 5), (330, 870, 5), (870, 880, 4)]
OUT_PX = 2250          # 7.5" @300DPI


def flower(r, lw):
    """꽃잎 6장 + 가운데 원(선 그림). 4배 크기로 그려 줄여서 테두리를 매끈하게 한다.
    돌려주는 값: ink(255=검은 선, 회색 단계 포함), fill(255=꽃이 덮는 자리)."""
    k = 4
    R, LW = r * k, lw * k
    s = int(2 * r + 4 * lw) * k
    fill = np.zeros((s, s), np.uint8)
    c = s / 2
    pr = R * 0.45
    for j in range(6):
        a = j * math.pi / 3 + math.pi / 6
        cv2.circle(fill, (int(c + (R - pr) * math.cos(a)), int(c + (R - pr) * math.sin(a))), int(pr), 255, -1, cv2.LINE_AA)
    cv2.circle(fill, (int(c), int(c)), int(R - pr), 255, -1, cv2.LINE_AA)
    fill = (fill > 127).astype(np.uint8) * 255
    ink = cv2.subtract(fill, cv2.erode(fill, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (LW, LW))))
    cv2.circle(ink, (int(c), int(c)), int(R * 0.27), 255, LW, cv2.LINE_AA)
    so = s // k
    ink = cv2.resize(ink, (so, so), interpolation=cv2.INTER_AREA)
    fill = (cv2.resize(fill, (so, so), interpolation=cv2.INTER_AREA) > 60).astype(np.uint8) * 255
    return ink, fill


def paste_flower(img, fx, fy, r, lw):
    fi, ff = flower(r, lw)
    s = fi.shape[0]
    x0, y0 = int(round(fx - s / 2)), int(round(fy - s / 2))
    reg = img[y0:y0 + s, x0:x0 + s]
    reg[ff > 0] = 255
    reg[:] = np.minimum(reg, 255 - fi)


def paste_heart(img, hx, hy, wd, lw):
    """(hx, hy) 중심, 폭 wd 인 하트(흰 바탕 + 검은 테두리). 4배로 그려 매끈하게."""
    k = 4
    t = np.linspace(0, 2 * math.pi, 400)
    sc = wd * k / 34.0
    S = int(wd * 1.2) * k
    pts = np.stack([S / 2 + 16 * np.sin(t) ** 3 * sc,
                    S / 2 - (13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)) * sc], -1)
    fill = np.zeros((S, S), np.uint8)
    cv2.fillPoly(fill, [pts.astype(np.int32)], 255, cv2.LINE_AA)
    fill = (fill > 127).astype(np.uint8) * 255
    ink = cv2.subtract(fill, cv2.erode(fill, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (lw * k, lw * k))))
    so = S // k
    ink = cv2.resize(ink, (so, so), interpolation=cv2.INTER_AREA)
    fill = (cv2.resize(fill, (so, so), interpolation=cv2.INTER_AREA) > 60).astype(np.uint8) * 255
    x0, y0 = int(round(hx - so / 2)), int(round(hy - so / 2))
    reg = img[y0:y0 + so, x0:x0 + so]
    reg[fill > 0] = 255
    reg[:] = np.minimum(reg, 255 - ink)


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
    up = np.abs(np.arctan2(yy - C0[1], xx - C0[0]) + math.pi / 2) < 0.30   # 찌니 발 쪽은 덜 지운다
    g[(rad0 < ERASE_R) | ((rad0 < 272) & ~up)] = 255
    # 손에 든 꽃: 잘리거나 줄기·찌꺼기가 붙은 원래 꽃을 지운다(새 꽃은 캐릭터를 옮긴 뒤 그린다). 찌니는 두 손으로 감싸 그대로.
    for fx, fy, _ in HELD:
        dd = np.hypot(xx - fx, yy - fy)
        ca = math.atan2(C0[1] - fy, C0[0] - fx)
        da = np.abs((np.arctan2(yy - fy, xx - fx) - ca + np.pi) % (2 * np.pi) - np.pi)
        g[(dd < HELD_R + 4) | ((da < 0.55) & (dd < HELD_R * 2.3))] = 255   # 꽃 + 가운데 쪽 줄기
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
    sil = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    ff = sil.copy() * 255
    cv2.floodFill(ff, np.zeros((h + 2, w + 2), np.uint8), (0, 0), 128)
    sil = (ff != 128).astype(np.uint8)          # 구멍 메운 실루엣
    dist = cv2.distanceTransform(sil, cv2.DIST_L2, 5)
    mk = np.zeros((h, w), np.int32)
    mk[cv2.erode(1 - sil, np.ones((5, 5), np.uint8)) > 0] = len(ANCHORS) + 1   # 바탕
    for i, (x, y) in enumerate(ANCHORS):
        cv2.circle(mk, (x, y), 35, i + 1, -1)
    for x, y, i in EXTRA_SEEDS:            # 맞닿은 캐릭터가 서로 먹지 않도록 씨앗 추가
        cv2.circle(mk, (x, y), 14, i + 1, -1)
    topo = (255 - cv2.normalize(dist, None, 0, 255, cv2.NORM_MINMAX)).astype(np.uint8)
    cv2.watershed(cv2.cvtColor(topo, cv2.COLOR_GRAY2BGR), mk)
    # 바탕·경계로 잡힌 선 화소는 가장 가까운 캐릭터 영역에 붙인다
    good = (mk >= 1) & (mk <= len(ANCHORS))
    _, near = cv2.distanceTransformWithLabels((~good).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(good)
    lut = np.zeros(near.max() + 1, int)
    lut[near[ys, xs]] = mk[ys, xs]
    lab = np.where(good, mk, lut[near]) - 1
    # 선 한 줄기(연결된 선)는 통째로 다수 쪽 캐릭터에 붙인다(경계에서 선이 갈라지지 않게)
    nc, cc = cv2.connectedComponents((g < 200).astype(np.uint8), connectivity=8)
    flat_cc, flat_lab = cc.ravel(), lab.ravel()
    sel = (flat_cc > 0) & (flat_lab >= 0)
    votes = np.zeros((nc, len(ANCHORS)), np.int64)
    np.add.at(votes, (flat_cc[sel], flat_lab[sel]), 1)
    tot = votes.sum(1)
    win = votes.argmax(1)
    solid = (tot > 0) & (votes.max(1) >= 0.8 * np.maximum(tot, 1))
    fix = solid[cc] & (cc > 0)
    lab = np.where(fix, win[cc], lab)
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
    for fx, fy, i in HELD:
        cx, cy = ANCHORS[i]
        dx = int(round((cx - C0[0]) * (spread - 1) + oc[0] - C0[0]))
        dy = int(round((cy - C0[1]) * (spread - 1) + oc[1] - C0[1]))
        paste_heart(canvas, fx + dx, fy + dy + 6, 136, 5)   # 꽃 자리에 하트(팔·손이 끊기지 않게)
    # 머리 위 하트(꽃 대신): 캐릭터마다 머리 꼭대기 위에 하트 하나
    for i, (tx, ty) in enumerate(TOPS):
        cx, cy = ANCHORS[i]
        dx = int(round((cx - C0[0]) * (spread - 1) + oc[0] - C0[0]))
        dy = int(round((cy - C0[1]) * (spread - 1) + oc[1] - C0[1]))
        paste_heart(canvas, tx + dx, ty + dy - 58, 84, 5)
    # 찌니는 두 손으로 꽃을 감싸 쥐고 있어 꽃 대신 하트를 쥐게 한다
    cx, cy = ANCHORS[1]
    dx = int(round((cx - C0[0]) * (spread - 1) + oc[0] - C0[0]))
    dy = int(round((cy - C0[1]) * (spread - 1) + oc[1] - C0[1]))
    paste_heart(canvas, JJINNY_FLOWER[0] + dx, JJINNY_FLOWER[1] + dy + 4, 122, 5)
    # 꽃 하트: 들고 있는 꽃들 안쪽에 들어가는 크기
    R = inner * 1.0                      # 하트 바깥 반지름 정도(가장 안쪽 선보다 안)
    sc = R / 17.5
    hy = oc[1] + 0.6 * sc                 # 하트 시각 중심 보정
    fl_r = int(R * 0.15)
    t = np.linspace(0, 2 * math.pi, 4000)
    per = np.hypot(np.diff(16 * np.sin(t) ** 3), np.diff(13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t))).sum() * sc
    n = int(per // (2.06 * fl_r))           # 꽃끼리 살짝 닿되 겹치지 않는 개수
    for k, (x, y) in enumerate(heart_pts(n)):
        if k == 0:      # 하트 위쪽 오목한 곳의 꽃은 빼서 글자 자리를 넓힌다
            continue
        paste_flower(canvas, oc[0] + x * sc, hy + y * sc, fl_r, 5)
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
