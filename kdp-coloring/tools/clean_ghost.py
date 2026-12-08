"""캐릭터 몸속에 비치는 배경 선(유령선) 지우기.
굵은 외곽선(T)으로 둘러싸인 '닫힌 칸' 안에서, 굵은 선이 아닌 가는 선·회색 흔적을 흰색으로 만든다.
주의: 가는 선(<= thin px)은 굵은 선 판정에서 빠지므로 얼굴·옷 무늬는 5px 이상이어야 남는다."""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi


def disk(r):
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return x * x + y * y <= r * r


def clean(im, open_r=2, close_r=3, max_area=0.10, boxes=None, protect=None, core=150):
    """im: RGB PIL(1600px). boxes: [(x0,y0,x1,y1)] 안에서만 처리(없으면 전체).
    protect: 처리에서 뺄 상자들."""
    g = np.array(im.convert("L"))
    dark = g < 120
    thick = ndi.binary_opening(dark, structure=disk(open_r))           # 굵은 선만
    thick_d = ndi.binary_dilation(thick, structure=disk(close_r))       # 작은 틈 메우기
    lab, n = ndi.label(~thick_d)
    H, W = g.shape
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])))
    areas = ndi.sum(np.ones_like(lab), lab, index=np.arange(1, n + 1))
    inside = np.zeros_like(dark)
    for i in range(1, n + 1):
        if i in border or areas[i - 1] > max_area * H * W:
            continue
        inside |= lab == i
    if boxes:
        m = np.zeros_like(inside)
        for x0, y0, x1, y1 in boxes:
            m[y0:y1, x0:x1] = True
        inside &= m
    if protect:
        for x0, y0, x1, y1 in protect:
            inside[y0:y1, x0:x1] = False
    keep = ndi.binary_dilation(thick, structure=disk(2))                # 굵은 선과 그 번짐은 유지
    out = np.array(im.convert("RGB"))
    # 가는 선 중 '진한 심(core 미만)'이 있는 줄은 무늬로 보고 남긴다 → 회색·옅은 흔적만 지움
    lines = g < core
    lab2, n2 = ndi.label(lines | keep, structure=np.ones((3, 3)))
    kept_lab = np.unique(lab2[keep])
    solid = np.isin(lab2, kept_lab[kept_lab > 0]) | (lines & ~inside)
    solid |= ndi.binary_dilation(lines, structure=disk(1)) & lines
    kill = inside & ~keep & ~lines & ~ndi.binary_dilation(lines & inside, structure=disk(1))
    out[kill] = 255
    return Image.fromarray(out), kill
