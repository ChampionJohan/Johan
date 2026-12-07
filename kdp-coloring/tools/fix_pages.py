#!/usr/bin/env python3
"""그림 쪽 손보기: Bana 모자에 빠진 빨대 그려 넣기, 49쪽 Bana·Jjinny 얼굴 다시 그리기.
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


def clean_gray(img, lo=40, hi=200):
    """연한 회색 얼룩(눈 반짝이 번짐·흐린 별 등)을 흰색으로, 진한 선은 검게. 선 가장자리 부드러움은 유지."""
    f = (img.astype(np.float32) - lo) * 255.0 / (hi - lo)
    img[:] = np.clip(f, 0, 255).astype(np.uint8)


def faint_strokes(o):
    """원본에서 흐리게(연회색) 그려진 선을 찾는다(막대·다리·모자·한복 선 등이 반쯤 사라져 보이는 곳).
    진한 선 바로 옆 번짐은 빼고, 진한 선에서 떨어진 가늘고 긴 연회색 줄만 고른다."""
    dark = (o < 120).astype(np.uint8)
    faint = ((o >= 120) & (o < 248)).astype(np.uint8)
    core = faint & (cv2.dilate(dark, np.ones((3, 3), np.uint8)) == 0)
    dd = cv2.distanceTransform(1 - dark, cv2.DIST_L2, 3)
    n, lab, st, _ = cv2.connectedComponentsWithStats(core, 8)
    far = np.bincount(lab.ravel(), weights=(dd > 4.5).ravel(), minlength=n)
    dt = cv2.distanceTransform(core, cv2.DIST_L2, 3)
    mx = np.zeros(n)
    np.maximum.at(mx, lab.ravel(), dt.ravel())
    keep = np.zeros(n, bool)
    for k in range(1, n):
        a, L = st[k, 4], max(st[k, 2], st[k, 3])
        keep[k] = a >= 20 and L >= 12 and mx[k] <= 3.5 and a / L <= 7 and far[k] >= 0.5 * a
    return keep[lab]


def darken_faint(img, m):
    """흐린 선을 다른 선처럼 진하고 굵게."""
    img[m] = 0
    ring = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    img[ring] = np.minimum(img[ring], 60)


def thicken_thin(img, max_r=1.9):
    """가는 선(볼·막대·다리·모자 선 등, 굵기 4px 이하)을 굵게: 화면에서 작게 보거나 인쇄할 때 끊겨 보이지 않도록."""
    ink = (img < 140).astype(np.uint8)
    dt = cv2.distanceTransform(ink, cv2.DIST_L2, 3)
    local = cv2.dilate(dt, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    thin = ((ink > 0) & (local <= max_r)).astype(np.uint8)
    grow = cv2.dilate(thin, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))) > 0
    img[grow] = np.minimum(img[grow], 20)


def clear_gray_fill(img):
    """색칠책에 맞지 않는 넓은 회색 칠(49쪽 김미 치마 등)을 흰색으로."""
    g = ((img > 90) & (img < 215)).astype(np.uint8)
    g = cv2.morphologyEx(g, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    img[cv2.dilate(g, np.ones((3, 3), np.uint8)) > 0] = 255


def line(img, pts, lw=5):
    x0, y0 = min(p[0] for p in pts) - 20, min(p[1] for p in pts) - 20
    x1, y1 = max(p[0] for p in pts) + 20, max(p[1] for p in pts) + 20
    m = np.zeros(((y1 - y0) * K, (x1 - x0) * K), np.uint8)
    P = np.array([((x - x0) * K, (y - y0) * K) for x, y in pts], np.int32)
    cv2.polylines(m, [P], False, 255, lw * K, cv2.LINE_AA)
    m = cv2.resize(m, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    reg = img[y0:y1, x0:x1]
    reg[:] = np.minimum(reg, 255 - m)


def copy_eye(img, src, dst):
    """멀쩡한 눈(src 중심)을 번진 눈(dst 중심) 자리에 그대로 옮겨 그린다."""
    def blob(c):
        n, lab, st, ce = cv2.connectedComponentsWithStats((img < 128).astype(np.uint8))
        k = min(range(1, n), key=lambda k: (ce[k][0] - c[0]) ** 2 + (ce[k][1] - c[1]) ** 2 if 15 < st[k][2] < 80 else 1e9)
        m = (lab == k).astype(np.uint8)
        cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        f = np.zeros_like(m)
        cv2.drawContours(f, cs, -1, 1, -1)
        return f, st[k]
    fs, (sx, sy, sw, sh, _) = blob(src)
    fd, _ = blob(dst)
    img[cv2.dilate(fd, np.ones((5, 5), np.uint8)) > 0] = 255          # 번진 눈 지우기
    dx, dy = dst[0] - src[0], dst[1] - src[1]
    m = cv2.dilate(fs, np.ones((3, 3), np.uint8))[sy - 2:sy + sh + 2, sx - 2:sx + sw + 2] > 0
    patch = img[sy - 2:sy + sh + 2, sx - 2:sx + sw + 2].copy()
    reg = img[sy - 2 + dy:sy + sh + 2 + dy, sx - 2 + dx:sx + sw + 2 + dx]
    reg[m] = np.minimum(reg[m], patch[m])


def fix05(img):
    copy_eye(img, (518, 833), (417, 850))     # Jjinny 왼눈 번짐
    erase_small(img, 543, 803, 578, 838)      # 오른눈 옆 얼룩
    erase_small(img, 393, 803, 422, 826)
    img[772:802, 546:594] = 255               # 머리 오른쪽 위 털 조각(선은 아래에서 다시 그림)
    img[690:715, 482:500] = 255               # 머리 위 떠 있는 작은 꺾쇠
    # 머리 둘레 오른쪽 위가 흐리거나 끊김 → 이어 그림
    line(img, [(530, 765), (545, 776), (558, 790), (568, 805), (575, 821), (579, 840)], 6)
    line(img, [(371, 787), (381, 778), (391, 771), (401, 766)], 6)   # 머리 왼쪽 윗선을 연기까지
    # 김미 치마가 진한 회색으로 칠해져 있음 → 주름 선(검정)만 남기고 흰색으로
    R = img[640:775, 870:1115]
    R[(R >= 22) & (R < 235)] = 255


def marshmallow(img, c, ang, w=46, h=36, lw=6, rad=9):
    """둥근 모서리 사각 마시멜로(흰 바탕 + 테두리)."""
    big = np.zeros((200 * K, 200 * K), np.uint8)
    rect = ((100 * K, 100 * K), (w * K, h * K), ang)
    box = cv2.boxPoints(rect).astype(np.int32)
    fill = np.zeros_like(big)
    cv2.fillPoly(fill, [box], 255)
    r = rad * K
    fill = cv2.morphologyEx(fill, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r, 2 * r)))
    edge = cv2.subtract(fill, cv2.erode(fill, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (lw * K, lw * K))))
    fill = cv2.resize(fill, (200, 200), interpolation=cv2.INTER_AREA)
    edge = cv2.resize(edge, (200, 200), interpolation=cv2.INTER_AREA)
    reg = img[c[1] - 100:c[1] + 100, c[0] - 100:c[0] + 100]
    reg[fill > 128] = 255
    reg[:] = np.minimum(reg, 255 - edge)


def fix25(img):
    # Jjinny: 꼬치 끝에 마시멜로가 빠지고 옆에 조각(d 모양)만 남음 → 마시멜로 그림 / 볼 옆 물방울 지움
    erase_small(img, 462, 938, 500, 982)
    erase_small(img, 539, 1018, 558, 1050)
    marshmallow(img, (488, 968), 60, w=58, h=46, lw=12, rad=16)       # 다른 친구들처럼 굵고 크게


def paste_char(img, box, x0, y0, h, flip=False, right=None, xy=None):
    """characters/intro.png 의 캐릭터를 잘라(이름 글자 제외) (x0, y0)에 높이 h 로 붙인다.
    캐릭터 윤곽 안은 흰색으로 덮어 뒤 그림 선이 비치지 않게 한다(앞에 선 친구)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from make_belongs_ring import cut
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    g = cv2.imread(os.path.join(root, "characters", "intro.png"), cv2.IMREAD_GRAYSCALE)
    c = cut(g, box)
    if flip:
        c = c[:, ::-1]
    sc = h / c.shape[0]
    c = cv2.resize(c, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
    c = cv2.erode(c, np.ones((2, 2), np.uint8))            # 줄인 만큼 얇아진 선을 그림 선 굵기에 맞춤
    ink = (c < 160).astype(np.uint8)
    sil = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    cs, _ = cv2.findContours(sil, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    fill = np.zeros_like(sil)
    cv2.drawContours(fill, cs, -1, 1, -1)
    H, W = c.shape
    if right is not None:
        x0 = right - W
    if xy is not None:                       # (가운데 x, 발끝 y)
        x0, y0 = int(xy[0] - W / 2), int(xy[1] - H)
    reg = img[y0:y0 + H, x0:x0 + W]
    f = fill[:reg.shape[0], :reg.shape[1]] > 0
    reg[f] = 255
    reg[:] = np.minimum(reg, c[:reg.shape[0], :reg.shape[1]])


PANNY = (800, 700, 1235, 1168)


def paste_cutout(img, name, x0, y0, h, keep=1.0):
    """characters/cutouts/<name>.png (+ _mask) 를 높이 h 로 키워 붙인다. 윤곽 안은 흰색으로 덮음."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    c = cv2.imread(os.path.join(root, "characters", "cutouts", name + ".png"), cv2.IMREAD_GRAYSCALE)
    m = cv2.imread(os.path.join(root, "characters", "cutouts", name + "_mask.png"), cv2.IMREAD_GRAYSCALE)
    sc = h / c.shape[0]
    c = cv2.resize(c, None, fx=sc, fy=sc, interpolation=cv2.INTER_CUBIC)
    c = cv2.GaussianBlur(c, (3, 3), 0)
    clean_gray(c, 60, 190)                                   # 키운 그림 선을 또렷하게
    c = cv2.erode(c, np.ones((2, 2), np.uint8))              # 선 굵기를 그림에 맞춤
    m = cv2.resize(m, (c.shape[1], c.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
    if keep < 1.0:                                           # 아랫부분(다리)은 앞 친구 뒤에 가려지게 잘라 냄
        c, m = c[:int(c.shape[0] * keep)], m[:int(m.shape[0] * keep)]
    H, W = c.shape
    x0, y0 = max(0, x0), max(0, y0)
    reg = img[y0:y0 + H, x0:x0 + W]
    reg[m[:reg.shape[0], :reg.shape[1]]] = 255
    reg[:] = np.minimum(reg, c[:reg.shape[0], :reg.shape[1]])
    full = np.zeros(img.shape, bool)
    full[y0:y0 + reg.shape[0], x0:x0 + reg.shape[1]] = m[:reg.shape[0], :reg.shape[1]]
    return full


def fix41(img):
    straw(img, (248, 702), 78)
    erase_small(img, 1110, 420, 1220, 640, max_area=6000)     # 패니 자리의 음표
    paste_cutout(img, "panny_cheer", 1000, 288, 385)          # 패니가 퍼레이드에 합류(응원 자세)


def char_mask(img, region, seed, k=15):
    """erase_char 와 같은 방법으로 캐릭터 덩어리 마스크만 구한다(전체 그림 크기)."""
    tmp = img.copy()
    sel = erase_char(tmp, region, seed, k)
    m = np.zeros(img.shape, bool)
    x0, y0 = region[:2]
    m[y0:y0 + sel.shape[0], x0:x0 + sel.shape[1]] = sel > 0
    return m


def behind(img, front, paste):
    """front=[(상자, 점)] 캐릭터들 '뒤에' 붙이기: paste 후 앞 캐릭터 부분을 원래대로 되돌린다."""
    masks = [char_mask(img, r, sd) for r, sd in front]
    keep = img.copy()
    paste(img)
    for m in masks:
        img[m] = keep[m]


def erase_char(img, region, seed, k=15):
    """region(x0,y0,x1,y1) 안에서 seed 점(캐릭터 얼굴 안쪽)이 속한 캐릭터 덩어리를 통째로 지운다.
    배경 흰 칸은 바깥에서 채워 구분하고, 가는 배경 선은 열기(open)로 떼어낸다."""
    x0, y0, x1, y1 = region
    R = img[y0:y1, x0:x1]
    white = (R > 128).astype(np.uint8)
    h, w = R.shape
    ff = white.copy()
    mask = np.zeros((h + 2, w + 2), np.uint8)
    for (px, py) in [(i, 0) for i in range(0, w, 7)] + [(i, h - 1) for i in range(0, w, 7)] + \
                    [(0, j) for j in range(0, h, 7)] + [(w - 1, j) for j in range(0, h, 7)]:
        if ff[py, px] == 1:
            cv2.floodFill(ff, mask, (px, py), 2)
    body = (ff != 2).astype(np.uint8)
    body = cv2.morphologyEx(body, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    n, lab = cv2.connectedComponents(body)
    sel = (lab == lab[seed[1] - y0, seed[0] - x0]).astype(np.uint8)
    sel = cv2.dilate(sel, np.ones((7, 7), np.uint8))
    R[sel > 0] = 255
    return sel


def paste_intro(img, name, cx, bottom, h):
    """intro.png 의 캐릭터를 가운데 x=cx, 발끝 y=bottom, 높이 h 로 붙인다."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from make_belongs_ring import CHARS
    box = dict(CHARS)[name]
    tmp = None
    del tmp
    paste_char(img, box, 0, 0, h, xy=(cx, bottom))


def swap_kapi(img, region, seed, name, hs=1.0, k=15, extra=(), after_erase=None, restore=()):
    """카피를 통째로 지우고 그 자리(가운데·발끝 맞춤)에 intro.png 의 다른 친구를 세운다(카피 비중 줄이기).
    extra: 몸을 지운 뒤 지울 카피 소품 [(상자, 점)], after_erase: 지운 뒤 붙이기 전에 할 일(가려졌던 뒤 그림 잇기),
    restore: 함께 지워진 뒤 그림(허수아비 등)을 원래대로 되돌릴 상자들(카피가 없는 곳만)."""
    pre = img.copy()
    sel = erase_char(img, region, seed, k)
    for x0, y0, x1, y1 in restore:
        img[y0:y1, x0:x1] = pre[y0:y1, x0:x1]
    for r, sd in extra:                      # 몸을 지운 뒤 남은 소품(모자 등)
        erase_char(img, r, sd, 9)
    if after_erase:
        after_erase(img)
    ys, xs = np.nonzero(sel)
    x0, y0 = region[:2]
    cx, bottom, h = x0 + (xs.min() + xs.max()) / 2, y0 + ys.max() - 3, (ys.max() - ys.min()) * hs
    cut = {"Panny_cheer": "panny_cheer", "Coco": "coco_happy", "Jjinny": "jjinny_happy",
           "Jjinny_wow": "jjinny_wow", "Bana": "bana_happy"}.get(name)
    if cut:                                  # 표정·자세를 손본 그림(characters/cutouts)
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        c = cv2.imread(os.path.join(root, "characters", "cutouts", cut + ".png"), 0)
        w = c.shape[1] * h / c.shape[0]
        paste_cutout(img, cut, int(cx - w / 2), int(bottom - h), int(h))
    else:
        paste_intro(img, name, cx, bottom, int(h))


# 오려 붙인 친구는 정면 차렷 자세뿐이라 서로 바라보는 원래 그림보다 생동감이 떨어짐 → 쓰지 않음.
# 카피를 줄일 쪽은 prompts_swap.md 로 새로 그려 받아 pages/orig 에 넣는다. (필요하면 쪽 번호를 USE_SWAPS 에)
USE_SWAPS = set()
SWAPS = {   # 쪽: (카피 둘레 상자, 카피 얼굴 안 한 점, 새 친구, 키 비율)
    "07": ((130, 150, 600, 1060), (332, 442), "Coco", 1.0),
    "08": ((20, 440, 540, 1232), (230, 610), "Coco", 1.0),
    "12": ((30, 488, 470, 1232), (248, 708), "Panny_cheer", 1.0, 15, (),
           lambda im: (arc(im, (310, 484), 90, 31, 0, 180, 6), arc(im, (310, 472), 88, 30, 10, 170, 5))),   # 북 아랫테
    "16": ((40, 460, 500, 1232), (215, 607), "Coco", 1.0),
    "23": ((30, 480, 480, 1200), (253, 670), "Bana", 0.95),
    "26": ((60, 80, 720, 1232), (329, 506), "Coco", 1.0, 15, [((60, 80, 740, 560), (379, 228))]),   # 레인저 모자도 지움
    "27": ((55, 600, 420, 1232), (180, 800), "Jjinny_wow", 0.95),   # 큰 나무를 보고 놀란 찌니
    "29": ((160, 400, 670, 1180), (278, 657), "Coco", 1.0),
    "31": ((150, 380, 660, 1210), (329, 581), "Kimmy", 0.95, 15,
           [((190, 380, 620, 580), (470, 450)), ((150, 690, 640, 1215), (300, 1020))], None,
           [(400, 100, 900, 398), (560, 398, 700, 600), (40, 250, 200, 900), (190, 300, 420, 398)]),   # 허수아비·옥수수 되살림
    "36": ((540, 520, 1050, 1232), (784, 758), "Rami", 1.0),
    "40": ((60, 440, 560, 1232), (228, 708), "Coco", 1.0),
    "43": ((100, 440, 700, 1240), (300, 700), "Coco", 1.0),
    "45": ((20, 260, 520, 1220), (240, 480), "Kimmy", 0.95),
}


def strawberry(img, cx, cy, w=46, h=50, lw=5):
    """패니 머리 생크림 위 딸기(흰 바탕+윤곽+씨+꼭지 잎). (cx,cy)=딸기 가운데."""
    K = 4
    x0, y0 = int(cx - w), int(cy - h)
    R = img[y0:y0 + 2 * h, x0:x0 + 2 * w]
    b = cv2.resize(R, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
    P = lambda x, y: (int((x - x0) * K), int((y - y0) * K))
    m = np.zeros_like(b)
    t = np.linspace(0, 2 * np.pi, 200)            # 위는 둥글고 아래는 뾰족한 딸기 모양
    xs = cx + (w / 2) * np.sin(t) * (1 - 0.35 * (np.cos(t) < 0) * -np.cos(t))
    ys = cy - (h / 2) * np.cos(t) * np.where(np.cos(t) > 0, 0.75, 1.15) + h * 0.05
    pts = np.array([P(x, y) for x, y in zip(xs, ys)], np.int32)
    cv2.fillPoly(m, [pts], 255, cv2.LINE_AA)
    b[m > 0] = 255
    cv2.polylines(b, [pts], True, 0, lw * K, cv2.LINE_AA)
    for dx, dy in [(-9, -2), (8, -4), (0, 8), (-12, 12), (11, 10), (-3, 20), (5, 22)]:     # 씨
        cv2.ellipse(b, P(cx + dx, cy + dy), (int(1.6 * K), int(3 * K)), 0, 0, 360, 0, -1, cv2.LINE_AA)
    top = cy - h * 0.38
    for ang in (-60, 0, 60):                       # 꼭지 잎
        r = np.deg2rad(ang)
        tip = (cx + 0.36 * w * np.sin(r), top - 0.3 * h * np.cos(r) + (4 if ang else 0))
        leaf = np.array([P(cx - 8, top + 4), P(*tip), P(cx + 8, top + 4)], np.int32)
        cv2.fillPoly(b, [leaf], 255, cv2.LINE_AA)
        cv2.polylines(b, [leaf], True, 0, int(3.5 * K), cv2.LINE_AA)
    R[:] = cv2.resize(b, (R.shape[1], R.shape[0]), interpolation=cv2.INTER_AREA)


def fix30(img):
    """패니: 바나와 찌니 사이 뒤에서 응원(다리는 두 친구 머리 뒤로 가려짐). 찌니는 둘레 선이 길과 이어져
    자동 마스크가 안 되므로 머리·연기 모양 타원으로 앞 부분을 지정한다."""
    keep = img.copy()
    bana = char_mask(img, (330, 150, 650, 760), (470, 470))
    pep = np.zeros(img.shape, np.uint8)
    cv2.ellipse(pep, (728, 478), (100, 90), 0, 0, 360, 1, -1)
    cv2.ellipse(pep, (737, 366), (42, 34), 0, 0, 360, 1, -1)
    paste_cutout(img, "panny_cheer", 545, 170, 360, keep=0.74)
    for m in (bana, pep > 0):
        img[m] = keep[m]


def fix25_more(img, pre):
    # 패니를 텐트 줄 앞으로(얼굴이 가리지 않게), 김미에게 마시멜로 꼬치
    tmp = pre.copy()
    m = paste_cutout(tmp, "panny_cheer", 623, 205, 420)
    m[:, :752] = False
    m[:, 872:] = False
    img[m] = tmp[m]
    cv2.line(img, (839, 578), (818, 560), 255, 11)          # 위쪽 옛 꼬치 조각(꼬치가 2개로 보임) 지움
    # 김미 마시멜로: 주먹에서 불 쪽으로(이전 위치 그대로), 굵기만 다른 친구들과 같게
    line(img, [(850, 604), (806, 640), (774, 666)], 10)
    marshmallow(img, (752, 684), -40, w=58, h=46, lw=12, rad=16)
    # 코코의 마시멜로가 오른손(꼬치) 바로 앞 바닥에 '톡' 떨어짐
    marshmallow(img, (492, 728), 18, w=52, h=42, lw=12, rad=15)
    for a, b in (((462, 708), (452, 700)), ((460, 730), (448, 730)), ((522, 708), (532, 700))):
        line(img, [a, b], 5)
    # 코코 표정: 어떡해~ (걱정 눈썹 + 동그란 입 + 땀방울)
    line(img, [(504, 362), (520, 356), (538, 348)], 6)
    line(img, [(652, 348), (670, 356), (686, 362)], 6)
    img[436:470, 586:610] = 255                              # Y 코 아래 줄을 짧게
    arc(img, (597, 452), 8, 10, 0, 360, 5)
    pts = [(712, 398), (703, 418), (704, 428), (712, 434), (720, 428), (721, 418), (712, 398)]
    line(img, pts, 5)


def fix35(img):
    # 카피 코: '1' 모양 한 획 → 다른 쪽과 같은 Y 모양 코
    erase_small(img, 470, 520, 590, 640)
    line(img, [(514, 551), (532, 567)], 6)
    line(img, [(550, 551), (532, 567)], 6)
    line(img, [(532, 567), (532, 593)], 6)
    # 입 위쪽(이마 오른쪽)에 튀어나온 혹 → 지우고 이마선을 자연스럽게 이음
    img[418:482, 558:604] = 255
    img[476:536, 584:613] = 255                               # 이마 끝 꺾인 곳·얼룩
    img[436:462, 550:562] = 255                               # 이마 위 작은 빗금
    img[458:494, 536:584] = 255                               # 이마선 이음매 혹
    img[489:500, 566:580] = 255                               # 얼굴 안 작은 점
    line(img, [(526, 464), (540, 470), (552, 476), (572, 484), (590, 492), (601, 502), (606, 517), (607, 532), (606, 545)], 7)   # 얼굴형 따라 둥글게


def fix16(img):
    # 바나 손: 위로 솟은 손가락 하나가 나쁜 손짓처럼 보임 → 둥근 주먹 손
    img[874:905, 983:1031] = 255
    arc(img, (1006, 912), 24, 20, 180, 360, 6)


def fix20_skirt(img):
    # 김미 치마(책상 뒤 띠)가 검게 칠해짐 → 흰 바탕 + 주름 줄만
    top = lambda x: int(773 + (x - 700) * 0.14)
    bot = lambda x: int(819 + (x - 700) * 0.14)
    poly = np.array([(668, top(668)), (884, top(884)), (884, bot(884)), (668, bot(668))], np.int32)
    cv2.fillPoly(img, [poly], 255)
    for x in range(705, 885, 36):
        line(img, [(x, top(x) - 2), (x + 3, bot(x) + 2)], 5)
    cv2.fillPoly(img, [np.array([(1022, 789), (1046, 789), (1053, 884), (1027, 884)], np.int32)], 255)


def fix38(img):
    # 패니 다리·치마 주름 선이 흐려 끊김 → 이어 그림
    line(img, [(939, 921), (940, 938), (941, 956)], 5)       # 왼다리 안쪽
    line(img, [(1017, 919), (1018, 937), (1019, 955)], 5)    # 오른다리 바깥쪽
    line(img, [(931, 818), (934, 831), (937, 845)], 4)       # 별 위 치마 주름
    img[935:946, 930:938] = 255                               # 다리 사이 작은 점
    # 카피 모자: 앞 이음선이 흐려 끊김, 오른쪽 둘레가 챙에 닿지 않음
    img[438:456, 300:309] = 255                               # 모자 위 작은 얼룩
    line(img, [(311, 391), (312, 410), (313, 428), (315, 447), (317, 470), (318, 479)], 8)   # 챙까지(다른 선만큼 굵게)
    line(img, [(350, 396), (372, 404), (388, 418), (398, 436), (402, 456)], 7)               # 오른쪽 둘레 굵게
    line(img, [(408, 409), (418, 419), (426, 430), (431, 440)], 7)                           # 모자 윗선 → 챙까지 이음
    img[472:492, 240:262] = 255                               # 귀 옆 작은 빗금
    line(img, [(403, 444), (402, 451), (400, 458)], 5)
    # 패니 손(국자 잡은 팔) 아래 끊긴 선
    line(img, [(997, 724), (1001, 737), (1008, 750)], 5)


def fix30_hand(img):
    # 라미가 흔드는 손: 오른쪽 윤곽이 빠짐 → 그림 / 손등의 점·웃는 입처럼 보이는 얼룩 지움
    img[522:535, 854:869] = 255
    img[542:563, 846:879] = 255
    line(img, [(851, 520), (856, 535), (856, 551), (849, 566)], 5)


def fix20(img):
    # 연필꽂이 맨 오른쪽 연필이 종이 선과 엉켜 보임 → 또렷한 연필로 다시 그림(꽂이 테두리 위까지만)
    body = np.array([(166, 1032), (192, 1032), (199, 968), (173, 968)], np.int32)
    tip = np.array([(173, 968), (199, 968), (189, 934)], np.int32)
    cv2.fillPoly(img, [body, tip], 255)
    cv2.polylines(img, [np.array([(166, 1032), (173, 968), (189, 934), (199, 968), (192, 1032)], np.int32)],
                  False, 0, 6, cv2.LINE_AA)
    line(img, [(173, 968), (199, 968)], 5)
    line(img, [(183, 952), (194, 952)], 4)                    # 연필심 경계


def fix18(img):
    # Panny: 치마의 별 아래쪽이 흐림 → 다시 그림. 별 양옆 지저분한 선 지움(들어 올린 다리는 치마 밑 신발로 충분)
    erase_small(img, 915, 752, 940, 805, 600)
    erase_small(img, 994, 758, 1015, 805, 600)
    line(img, [(950, 815), (967, 801), (989, 812)], 5)
    # 들어 올린 오른쪽 다리: 신발이 치마에 붙어 다리가 안 보임 → 신발을 뒤로 옮기고 다리 두 선을 그림
    x0, y0, x1, y1, dx, dy = 1036, 824, 1140, 950, 26, 30
    R = img[y0:y1, x0:x1].copy()
    n, lab, st, _ = cv2.connectedComponentsWithStats((R < 128).astype(np.uint8), 8)
    m = lab == 1 + np.argmax(st[1:, 4])
    m[:, :12] = False
    fill = np.zeros_like(R)
    cv2.fillPoly(fill, [cv2.convexHull(cv2.findNonZero(m.astype(np.uint8)))], 255)
    shoe = np.where(fill > 0, R, 255).astype(np.uint8)
    img[y0:y1, x0:x1][cv2.dilate(fill, np.ones((5, 5), np.uint8)) > 0] = 255
    reg = img[y0 + dy:y1 + dy, x0 + dx:x1 + dx]
    reg[fill > 0] = 255
    reg[:] = np.minimum(reg, shoe)
    img[864:886, 1034:1054] = 255                              # 옛 다리 아랫선 끝(꺾인 곳)
    line(img, [(1022, 863), (1036, 878), (1060, 902), (1083, 925)], 6)
    line(img, [(1064, 829), (1086, 849), (1104, 870)], 6)       # 앞다리만큼 굵게, 위(허벅지)로 갈수록 조금 더 넓게


def fix49(img):
    copy_eye(img, (807, 816), (700, 806))     # Jjinny 왼눈 번짐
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
    # Jjinny: 벌린 부리 → 원래 캐릭터의 작은 부리
    erase_small(img, 715, 805, 790, 865)
    arc(img, (752, 830), 20, 9, 180, 360, 5)
    arc(img, (752, 830), 20, 13, 0, 180, 5)


def fix13_shoe(img):
    # 김미 오른발: 신발 없이 양말만 → 왼발(신발+양말)을 그대로 옮겨 두 발을 똑같이
    pre = img.copy()
    src = img[802:866, 66:182].copy()
    img[802:850, 180:286] = 255                              # 옛 오른발만(아래 찌니 머리선은 남김)
    img[802:866, 176:292] = np.minimum(img[802:866, 176:292], src)
    img[788:802, 254:264] = 255                              # 옛 오른발 다리선 남은 조각
    line(img, [(283, 808), (281, 790), (279, 772)], 7)        # 다리 옆선을 치마까지 곧게 이음(왼발과 같게)
    line(img, [(237, 790), (238, 797), (239, 805)], 6)        # 김미 왼다리(그림 오른쪽): 치마~양말 사이 다리선 2개(A처럼)
    line(img, [(261, 786), (262, 799), (264, 813)], 6)
    img[836:872, 258:304] = np.minimum(img[836:872, 258:304], pre[836:872, 258:304])   # 찌니 머리 윗선(혹) 되살림
    erase_small(img, 230, 888, 264, 910, 500)                 # 찌니 이마의 작은 얼룩


_pre25 = [None]

FIXES = {
    "04": lambda im: straw(im, (700, 410), 80),
    "24": lambda im: straw(im, (397, 198), 74, w=11, erase_knob=(397, 172, 22)),
    "41": fix41,
    "47": lambda im: (cv2.line(im, (627, 786), (673, 786), 0, 5, cv2.LINE_AA), straw(im, (650, 800), 70, w=11, erase_knob=(650, 773, 19))),
    "49": lambda im: (fix49(im), behind(im, [((40, 150, 490, 720), (233, 350)), ((470, 150, 880, 720), (600, 380))],   # 깜짝! 패니가 카피·코코 뒤에 숨어 얼굴만 빼꼼
                                         lambda m: paste_cutout(m, "panny_cheer", 341, 91, 420))),
    "25": lambda im: (fix25(im), _pre25.__setitem__(0, im.copy()), behind(im, [((430, 150, 760, 720), (560, 451)), ((760, 150, 1200, 740), (939, 487))],
                                       lambda m: paste_cutout(m, "panny_cheer", 623, 205, 420)),
                       fix25_more(im, _pre25[0])),
    "22": lambda im: (line(im, [(744, 513), (755, 505), (766, 500)], 6),   # 김미 머리선이 리본까지 닿지 않음
                      erase_small(im, 810, 440, 826, 460, 200)),
    "30": lambda im: (fix30(im), fix30_hand(im)),
    "20": lambda im: (fix20(im), fix20_skirt(im)),
    "35": fix35,
    "16": fix16,
    "18": fix18,
    "38": fix38,
    "36": lambda im: line(im, [(374, 822), (380, 836), (386, 850), (391, 863), (396, 876)], 5),   # 바나 한복 오른쪽 옆선 끊김
    "13": lambda im: (cv2.ellipse(im, (955, 792), (38, 34), 0, 0, 360, 255, -1),   # 겹친 바나 발끝 정리
                      strawberry(im, 955, 808, w=64, h=66),      # 패니 머리 생크림 위 딸기
                      fix13_shoe(im)),
    "05": fix05,
}


def main():
    book = sys.argv[1]
    pages = os.path.join(book, "pages")
    orig = os.path.join(pages, "orig")
    os.makedirs(orig, exist_ok=True)
    names = sorted(f[:-4] for f in os.listdir(pages) if f[:-4].isdigit() and f.endswith(".png"))
    for n in names:                          # 모든 쪽: 회색 얼룩 정리 + 쪽별 손보기
        src = os.path.join(orig, f"{n}.png")
        if not os.path.exists(src):
            shutil.copy2(os.path.join(pages, f"{n}.png"), src)
        im = cv2.imread(src, cv2.IMREAD_GRAYSCALE)
        fm = faint_strokes(im)
        clean_gray(im)
        clear_gray_fill(im)
        darken_faint(im, fm)
        if n in SWAPS and n in USE_SWAPS:
            swap_kapi(im, *SWAPS[n])
        if n in FIXES:
            FIXES[n](im)
            print("고침:", n)
        thicken_thin(im)
        cv2.imwrite(os.path.join(pages, f"{n}.png"), im)


if __name__ == "__main__":
    main()
