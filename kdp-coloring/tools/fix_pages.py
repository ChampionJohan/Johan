#!/usr/bin/env python3
"""그림 쪽 손보기: Bana 모자에 빠진 빨대 그려 넣기, 49쪽 Bana·Peppy 얼굴 다시 그리기.
원본은 world/usa/pages/orig/ 에 한 번만 백업하고, 항상 원본에서 다시 만든다(여러 번 돌려도 같은 결과).
사용: python3 tools/fix_pages.py world/usa
"""
import math
import os
import shutil
import sys

import cv2
import numpy as np

K = 4  # 슈퍼샘플


def _patch(img, x0, y0, x1, y1):
    return img[y0:y1, x0:x1]


def straw(img, base, length, w=13, lw=5, lean=0.18, hook=0.45, erase_knob=None):
    """모자 꼭대기(base)에서 위로 솟고 끝이 오른쪽으로 꺾인 빨대. base 아래(모자 쪽)는 그리지 않는다."""
    bx, by = base
    if erase_knob:                           # 원래 꼭지(동그란 손잡이) 지우기
        kx, ky, kr = erase_knob
        cv2.circle(img, (kx, ky), kr, 255, -1)
    top = (bx + lean * length, by - length)
    hx = top[0] + hook * length * math.cos(math.radians(-15))
    hy = top[1] - hook * length * math.sin(math.radians(-15)) * -1
    pts = [(bx, by + 4), (bx + lean * length * 0.55, by - length * 0.6), top, (hx, hy)]
    x0, y0 = int(min(p[0] for p in pts) - 40), int(min(p[1] for p in pts) - 40)
    x1, y1 = int(max(p[0] for p in pts) + 40), int(by + 6)
    H, W = (y1 - y0) * K, (x1 - x0) * K
    P = np.array([((x - x0) * K, (y - y0) * K) for x, y in pts], np.int32)
    outer = np.zeros((H, W), np.uint8)
    inner = np.zeros((H, W), np.uint8)
    cv2.polylines(outer, [P], False, 255, (w + 2 * lw) * K, cv2.LINE_AA)
    cv2.polylines(inner, [P], False, 255, w * K, cv2.LINE_AA)
    ink = cv2.subtract(outer, inner)
    # 꺾이는 곳 주름(두 줄)
    tx, ty = P[2]
    vx, vy = P[2] - P[1]
    n = math.hypot(vx, vy)
    ux, uy = vx / n, vy / n
    for d in (-0.10, 0.02):
        cx, cy = tx + ux * d * length * K - ux * 0.12 * length * K, ty + uy * d * length * K - uy * 0.12 * length * K
        px, py = -uy, ux
        a = (int(cx + px * w * K / 2), int(cy + py * w * K / 2))
        b = (int(cx - px * w * K / 2), int(cy - py * w * K / 2))
        cv2.line(ink, a, b, 255, max(2, lw - 2) * K, cv2.LINE_AA)
    ink = cv2.resize(ink, (W // K, H // K), interpolation=cv2.INTER_AREA)
    cover = cv2.resize(outer, (W // K, H // K), interpolation=cv2.INTER_AREA) > 100
    reg = img[y0:y1, x0:x1]
    keep = np.zeros_like(cover)
    keep[: by - y0 - 1, :] = True             # 모자 테두리 위로만
    reg[cover & keep] = 255
    reg[keep] = np.minimum(reg[keep], 255 - ink[keep])


def arc(img, c, ax, ay, a0, a1, lw):
    big = np.full((img.shape[0] * 1, img.shape[1] * 1), 0, np.uint8)
    x0, y0 = c[0] - ax - 20, c[1] - ay - 20
    S = (2 * ax + 40) * K, (2 * ay + 40) * K
    m = np.zeros((S[1], S[0]), np.uint8)
    cv2.ellipse(m, ((ax + 20) * K, (ay + 20) * K), (ax * K, ay * K), 0, a0, a1, 255, lw * K, cv2.LINE_AA)
    m = cv2.resize(m, (S[0] // K, S[1] // K), interpolation=cv2.INTER_AREA)
    reg = img[y0:y0 + m.shape[0], x0:x0 + m.shape[1]]
    reg[:] = np.minimum(reg, 255 - m)
    del big


def circle(img, c, r, lw):
    arc(img, c, r, r, 0, 360, lw)


def erase_small(img, x0, y0, x1, y1, max_area=2500):
    """상자 안의 작은 선 덩어리(눈·입·볼 등)만 지운다. 얼굴 테두리 같은 큰 선은 남긴다."""
    reg = img[y0:y1, x0:x1]
    n, lab, st, _ = cv2.connectedComponentsWithStats((reg < 235).astype(np.uint8), connectivity=8)
    for k in range(1, n):
        x, y, w, h, a = st[k]
        touches = x == 0 or y == 0 or x + w == reg.shape[1] or y + h == reg.shape[0]
        if a < max_area and not touches:
            reg[cv2.dilate((lab == k).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0] = 255


def fix49(img):
    # Bana: 한쪽만 감긴 눈·치우친 입 → 원래 캐릭터처럼 두 눈 웃는 눈(^ ^), 가운데 작은 웃음, 볼 터치
    erase_small(img, 405, 735, 652, 845)
    erase_small(img, 585, 715, 641, 800)                     # 오른쪽에 남은 원래 눈·볼
    img[755:800, 615:644] = 255                              # 얼굴 테두리 안쪽에 붙은 볼 조각
    cx, cy = 512, 785
    for ex in (cx - 50, cx + 50):
        arc(img, (ex, cy + 6), 18, 14, 200, 340, 5)        # ^ 모양 감은 눈
    arc(img, (cx, cy + 22), 16, 12, 20, 160, 5)             # 웃는 입
    for bx in (cx - 88, cx + 88):
        circle(img, (bx, cy + 26), 15, 3)                    # 볼
    # Peppy: 벌린 부리 → 원래 캐릭터의 작은 부리
    erase_small(img, 715, 805, 790, 865)
    arc(img, (752, 830), 20, 9, 180, 360, 5)
    arc(img, (752, 830), 20, 13, 0, 180, 5)


FIXES = {
    "04": lambda im: straw(im, (700, 410), 80),
    "24": lambda im: straw(im, (397, 198), 74, w=11, erase_knob=(397, 172, 22)),
    "41": lambda im: straw(im, (248, 702), 78),
    "47": lambda im: (cv2.line(im, (627, 786), (673, 786), 0, 5, cv2.LINE_AA), straw(im, (650, 800), 70, w=11, erase_knob=(650, 773, 19))),
    "49": fix49,
}


def main():
    book = sys.argv[1]
    pages = os.path.join(book, "pages")
    orig = os.path.join(pages, "orig")
    os.makedirs(orig, exist_ok=True)
    for n, fn in FIXES.items():
        src = os.path.join(orig, f"{n}.png")
        if not os.path.exists(src):
            shutil.copy2(os.path.join(pages, f"{n}.png"), src)
        im = cv2.imread(src, cv2.IMREAD_GRAYSCALE)
        fn(im)
        cv2.imwrite(os.path.join(pages, f"{n}.png"), im)
        print("고침:", n)


if __name__ == "__main__":
    main()
