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


def clean_gray(img, lo=40, hi=200):
    """연한 회색 얼룩(눈 반짝이 번짐·흐린 별 등)을 흰색으로, 진한 선은 검게. 선 가장자리 부드러움은 유지."""
    f = (img.astype(np.float32) - lo) * 255.0 / (hi - lo)
    img[:] = np.clip(f, 0, 255).astype(np.uint8)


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
    copy_eye(img, (518, 833), (417, 850))     # Peppy 왼눈 번짐
    erase_small(img, 543, 803, 578, 838)      # 오른눈 옆 얼룩
    erase_small(img, 393, 803, 422, 826)


def marshmallow(img, c, ang, w=46, h=36, lw=6):
    """둥근 모서리 사각 마시멜로(흰 바탕 + 테두리)."""
    big = np.zeros((200 * K, 200 * K), np.uint8)
    rect = ((100 * K, 100 * K), (w * K, h * K), ang)
    box = cv2.boxPoints(rect).astype(np.int32)
    fill = np.zeros_like(big)
    cv2.fillPoly(fill, [box], 255)
    r = 9 * K
    fill = cv2.morphologyEx(fill, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r, 2 * r)))
    edge = cv2.subtract(fill, cv2.erode(fill, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (lw * K, lw * K))))
    fill = cv2.resize(fill, (200, 200), interpolation=cv2.INTER_AREA)
    edge = cv2.resize(edge, (200, 200), interpolation=cv2.INTER_AREA)
    reg = img[c[1] - 100:c[1] + 100, c[0] - 100:c[0] + 100]
    reg[fill > 128] = 255
    reg[:] = np.minimum(reg, 255 - edge)


def fix25(img):
    # Peppy: 꼬치 끝에 마시멜로가 빠지고 옆에 조각(d 모양)만 남음 → 마시멜로 그림 / 볼 옆 물방울 지움
    erase_small(img, 462, 938, 500, 982)
    erase_small(img, 539, 1018, 558, 1050)
    marshmallow(img, (490, 972), 60)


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


def paste_cutout(img, name, x0, y0, h):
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
    H, W = c.shape
    x0, y0 = max(0, x0), max(0, y0)
    reg = img[y0:y0 + H, x0:x0 + W]
    reg[m[:reg.shape[0], :reg.shape[1]]] = 255
    reg[:] = np.minimum(reg, c[:reg.shape[0], :reg.shape[1]])


def fix41(img):
    straw(img, (248, 702), 78)
    erase_small(img, 1110, 420, 1220, 640, max_area=6000)     # 패니 자리의 음표
    paste_cutout(img, "panny_cheer", 1000, 288, 385)          # 패니가 퍼레이드에 합류(응원 자세)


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


def swap_kapi(img, region, seed, name, hs=1.0, k=15, extra=(), after_erase=None):
    """카피를 통째로 지우고 그 자리(가운데·발끝 맞춤)에 intro.png 의 다른 친구를 세운다(카피 비중 줄이기).
    extra: 몸을 지운 뒤 지울 카피 소품 [(상자, 점)], after_erase: 지운 뒤 붙이기 전에 할 일(가려졌던 뒤 그림 잇기)."""
    sel = erase_char(img, region, seed, k)
    for r, sd in extra:                      # 몸을 지운 뒤 남은 소품(모자 등)
        erase_char(img, r, sd, 9)
    if after_erase:
        after_erase(img)
    ys, xs = np.nonzero(sel)
    x0, y0 = region[:2]
    cx, bottom, h = x0 + (xs.min() + xs.max()) / 2, y0 + ys.max() - 3, (ys.max() - ys.min()) * hs
    if name == "Panny_cheer":
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        c = cv2.imread(os.path.join(root, "characters", "cutouts", "panny_cheer.png"), 0)
        w = c.shape[1] * h / c.shape[0]
        paste_cutout(img, "panny_cheer", int(cx - w / 2), int(bottom - h), int(h))
    else:
        paste_intro(img, name, cx, bottom, int(h))


SWAPS = {   # 쪽: (카피 둘레 상자, 카피 얼굴 안 한 점, 새 친구, 키 비율)
    "07": ((130, 150, 600, 1060), (332, 442), "Coco", 1.0),
    "08": ((20, 440, 540, 1232), (230, 610), "Coco", 1.0),
    "12": ((30, 488, 470, 1232), (248, 708), "Panny_cheer", 1.0, 15, (),
           lambda im: (arc(im, (310, 484), 90, 31, 0, 180, 6), arc(im, (310, 472), 88, 30, 10, 170, 5))),   # 북 아랫테
    "16": ((40, 460, 500, 1232), (215, 607), "Coco", 1.0),
    "23": ((30, 480, 480, 1200), (253, 670), "Bana", 0.95),
    "26": ((60, 80, 720, 1232), (329, 506), "Coco", 1.0, 15, [((60, 80, 740, 560), (379, 228))]),   # 레인저 모자도 지움
    "27": ((60, 580, 330, 990), (205, 743), "Peppy", 0.95),
    "29": ((160, 400, 670, 1180), (278, 657), "Coco", 1.0),
    "31": ((150, 380, 660, 1210), (329, 581), "Kimmy", 0.95),
    "36": ((540, 520, 1050, 1232), (784, 758), "Rami", 1.0),
    "40": ((60, 440, 560, 1232), (228, 708), "Coco", 1.0),
    "43": ((100, 440, 700, 1240), (300, 700), "Coco", 1.0),
    "45": ((20, 260, 520, 1220), (240, 480), "Kimmy", 0.95),
}


def fix18(img):
    # Panny: 치마의 별 아래쪽이 흐림 → 다시 그림 / 들어 올린 다리가 빠짐 → 다리 윗선 추가
    line(img, [(950, 815), (967, 801), (989, 812)], 5)
    line(img, [(1018, 836), (1033, 845), (1053, 857)], 5)


def fix49(img):
    copy_eye(img, (807, 816), (700, 806))     # Peppy 왼눈 번짐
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
    "41": fix41,
    "47": lambda im: (cv2.line(im, (627, 786), (673, 786), 0, 5, cv2.LINE_AA), straw(im, (650, 800), 70, w=11, erase_knob=(650, 773, 19))),
    "49": fix49,
    "18": fix18,
    "05": fix05,
    "25": fix25,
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
        clean_gray(im)
        if n in SWAPS:
            swap_kapi(im, *SWAPS[n])
        if n in FIXES:
            FIXES[n](im)
            print("고침:", n)
        cv2.imwrite(os.path.join(pages, f"{n}.png"), im)


if __name__ == "__main__":
    main()
