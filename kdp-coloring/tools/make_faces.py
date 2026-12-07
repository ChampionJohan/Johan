#!/usr/bin/env python3
"""characters/intro.png 에서 친구 7명을 한 명씩 잘라 characters/faces/<Name>.png 로 저장.
넉넉한 구역 안에서 캐릭터 선 덩어리(가장 큰 덩어리 + 그 근처 조각: 딸기·김·빨대 등)만 골라,
옆 친구나 이름 글자는 지우고 둘레에 여백을 두어 잘리지 않게 한다."""
import os
import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGION = {  # 1264px 기준 넉넉한 구역(이름 글자 줄은 제외)
    "Kapi": (15, 175, 335, 660), "Coco": (325, 185, 645, 660), "Kimmy": (625, 240, 925, 660),
    "Bana": (915, 170, 1245, 660), "Jjinny": (95, 715, 445, 1170), "Rami": (435, 725, 795, 1172),
    "Panny": (790, 735, 1185, 1172),
}
PAD = 24

im = cv2.imread(os.path.join(ROOT, "characters", "intro.png"), cv2.IMREAD_GRAYSCALE)
s = im.shape[1] / 1264
for name, box in REGION.items():
    x0, y0, x1, y1 = (int(v * s) for v in box)
    reg = im[y0:y1, x0:x1]
    n, lab, st, _ = cv2.connectedComponentsWithStats((reg < 160).astype(np.uint8), 8)
    big = 1 + int(np.argmax(st[1:, 4]))
    bx, by, bw, bh = st[big][:4]
    if bx == 0 or by == 0 or bx + bw == reg.shape[1] or by + bh == reg.shape[0]:
        print("※ 구역 끝에 닿음(잘릴 수 있음):", name)
    near = 30 * s
    keep = np.zeros(reg.shape, bool)
    for k in range(1, n):
        x, y, w, h, a = st[k]
        touches = x == 0 or y == 0 or x + w == reg.shape[1] or y + h == reg.shape[0]
        if k != big and touches:            # 액자 선·제목·이름 글자·옆 친구 조각
            continue
        if x + w < bx - near or x > bx + bw + near or y + h < by - near or y > by + bh + near:
            continue
        keep |= lab == k
    ys, xs = np.nonzero(keep)
    cx0, cy0, cx1, cy1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    # 선 둘레의 부드러운 가장자리까지 살리기
    m = cv2.dilate(keep.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    out = np.where(m, reg, 255).astype(np.uint8)
    out = out[cy0:cy1, cx0:cx1]
    p = int(PAD * s)
    out = cv2.copyMakeBorder(out, p, p, p, p, cv2.BORDER_CONSTANT, value=255)
    out[out > 200] = 255
    cv2.imwrite(os.path.join(ROOT, "characters", "faces", name + ".png"), out)
    print(name, out.shape)
