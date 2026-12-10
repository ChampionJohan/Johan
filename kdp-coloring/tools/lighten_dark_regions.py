#!/usr/bin/env python3
"""컬러 가이드의 '어두운 칠 영역'을 밝게 보정한다 (flatten_color_guide.py 다음에 실행).
- 대상: 선(#232323)이 아닌 칠 영역 중 밝기가 낮은(어두운) 영역. 눈동자처럼 작고 동그란 영역과 밤하늘 같은 큰 배경은 제외.
- 방법: 색상(hue)은 유지하고 밝기를 올려 '진한 갈색/남색/회색' 정도로 만든다(완전한 검정 금지).
- 원본은 color_guide/pre_lighten/ 에 한 번만 백업(이미 있으면 백업본에서 다시 시작 → 여러 번 실행해도 안전).
사용: WORLD=usa python3 -I tools/lighten_dark_regions.py 01 02 ...   (인자 없으면 01~50 전부)"""
import os, sys, shutil, colorsys
import numpy as np
from PIL import Image
from scipy.ndimage import label, find_objects

world = os.environ.get('WORLD', 'usa')
base = f'/home/user/Johan/kdp-coloring/world/{world}/color_guide/'
LUM = float(os.environ.get('LUM', 85))          # 이 밝기보다 어두우면 보정 대상
MIN_V = float(os.environ.get('MINV', 0.46))    # 보정 후 최소 밝기(V)
SKIP_BIG = 0.06                                 # 화면의 6% 넘는 영역은 배경(밤하늘 등)이라 건드리지 않음
os.makedirs(base + 'pre_lighten', exist_ok=True)
names = sys.argv[1:] or [f'{i:02d}' for i in range(1, 51)]
total = 0
for n in names:
    src = base + f'{n}_color.png'
    bak = base + f'pre_lighten/{n}_color.png'
    if not os.path.exists(src):
        continue
    if not os.path.exists(bak):
        shutil.copy(src, bak)
    a = np.array(Image.open(bak).convert('RGB'))
    ai = a.astype(int)
    isline = np.abs(ai - 35).max(2) < 3
    lum = ai.mean(2)
    cand = (lum < LUM) & ~isline
    lab, k = label(cand)
    out = a.copy()
    H, W = lum.shape
    cnt = 0
    for i, sl in enumerate(find_objects(lab), 1):
        m = lab[sl] == i
        area = int(m.sum())
        if area < 40 or area > SKIP_BIG * H * W:
            continue
        h, w = m.shape
        fill = area / float(h * w)
        # 눈동자 판정: 작고(<900px) 거의 정사각이며 꽉 찬 원형 → 건드리지 않음
        if area < 900 and 0.6 < h / float(w) < 1.7 and fill > 0.6:
            continue
        px = ai[sl][m]
        r, g, b = np.median(px, axis=0) / 255.0
        hh, ss, vv = colorsys.rgb_to_hsv(r, g, b)
        v2 = max(MIN_V, vv * 1.6)
        s2 = min(ss, 0.75) if ss > 0.15 else ss
        nr, ng, nb = colorsys.hsv_to_rgb(hh, s2, min(v2, 0.62))
        out[sl][m] = [int(nr * 255), int(ng * 255), int(nb * 255)]
        cnt += 1
    Image.fromarray(out).save(src)
    total += cnt
    print(n, 'lightened', cnt)
print('total', total)
