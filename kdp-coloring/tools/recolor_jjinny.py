#!/usr/bin/env python3
"""표지 그림에서 찌니(Jjinny)의 빨간 몸을 흰색(찐빵 색)으로 바꾼다.
(빨간 병아리는 삼양 불닭 '페포'와 닮아 보여서) 원본은 art_final_red.png 로 보관.
사용: python3 tools/recolor_jjinny.py world/usa
"""
import json
import os
import sys

import cv2
import numpy as np

WHITE = "#FFFBF2"          # 살짝 따뜻한 흰색


def recolor_art(src, dst, boxes):
    g = cv2.imread(src)
    h = cv2.cvtColor(g, cv2.COLOR_BGR2HSV)
    red = (((h[..., 0] <= 8) | (h[..., 0] >= 172)) & (h[..., 1] > 110) & (h[..., 2] > 70)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(red)
    m = np.zeros(red.shape, np.uint8)
    for k in range(1, n):
        x, y, w, hh, a = st[k]
        if a > 300 and any(x >= b[0] and y >= b[1] and x + w <= b[2] and y + hh <= b[3] for b in boxes):
            m[lab == k] = 1
    # 둘레 번짐(빨강→검정 사이)까지
    soft = ((h[..., 0] <= 10) | (h[..., 0] >= 170)) & (h[..., 1] > 60)
    m = ((cv2.dilate(m, np.ones((5, 5), np.uint8)) > 0) & soft) | (m > 0)
    L = cv2.cvtColor(g, cv2.COLOR_BGR2LAB).astype(np.float32)
    med = np.median(L[..., 0][m])
    out = L.copy()
    out[..., 0][m] = np.clip(L[..., 0][m] * 250 / med, 0, 255)      # 밝기(그늘·윤곽 번짐)는 비율로 유지
    out[..., 1][m] = 129
    out[..., 2][m] = 133
    cv2.imwrite(dst, cv2.cvtColor(out.astype(np.uint8), cv2.COLOR_LAB2BGR))
    return int(m.sum())


def main():
    book = sys.argv[1]
    c = os.path.join(book, "cover")
    # 앞표지 그림(1264px): 찌니 몸·두 날개 (빨간 왼쪽 운동화는 그대로)
    print("앞표지:", recolor_art(os.path.join(c, "art_final_red.png"), os.path.join(c, "art_final.png"),
                              [(20, 780, 400, 1060)]))
    # 뒤표지 색칠 예시(13쪽): 찌니 몸 칠 색을 흰색으로
    p = os.path.join(c, "color", "13.json")
    s = json.load(open(p))
    for e in s:
        if len(e) == 3 and e[2].upper() == "#F2645A" and 100 < e[0] < 450 and 820 < e[1] < 1150:
            e[2] = WHITE
    json.dump(s, open(p, "w"))


if __name__ == "__main__":
    main()
