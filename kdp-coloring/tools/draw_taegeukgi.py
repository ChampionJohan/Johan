#!/usr/bin/env python3
"""대한민국 태극기 선화를 정확한 기하로 그린다 (AI 그림은 건곤감리를 틀리므로 직접 합성).

  python3 tools/draw_taegeukgi.py out.png [width_px] [--color]

배치(정면, 가로 3 : 세로 2):
  왼쪽 위 = 건(乾) 세 줄 모두 이어진 선   ☰  (3번)
  오른쪽 위 = 감(坎) 끊김-이어짐-끊김      ☵  (5번)
  왼쪽 아래 = 리(離) 이어짐-끊김-이어짐   ☲  (4번)
  오른쪽 아래 = 곤(坤) 세 줄 모두 끊김    ☷  (6번)
  가운데 태극: 위쪽 빨강, 아래쪽 파랑 (색칠용 선화에서는 비워 둠)
각 괘의 막대는 깃발 중심에서 모서리로 향하는 대각선과 나란히(중심을 향해) 놓이고, 세 줄은 대각선에 수직 방향으로 쌓인다.
"""
import math, sys
from PIL import Image, ImageDraw

W, H = 3.0, 2.0
CIRCLE_R = 0.5          # 태극 반지름 (세로의 1/4)
BAR_LEN = 0.70          # 막대 길이 (대각선 방향, 중심을 향함)
BAR_T = 0.11            # 막대 두께
GAP = 0.055             # 막대 간격
DIST = 1.10             # 중심에서 괘 중심까지 거리
TRIGRAMS = {            # 각도(깃발 중심 기준 모서리 방향), 줄 모양: True=이어짐
    "geon": (-1, -1, (True, True, True)),   # 왼쪽 위
    "gam":  (+1, -1, (False, True, False)), # 오른쪽 위
    "ri":   (-1, +1, (True, False, True)),  # 왼쪽 아래
    "gon":  (+1, +1, (False, False, False)),# 오른쪽 아래
}


def _poly_bar(cx, cy, ang, along, across, length, thick):
    """대각선 방향(ang) 기준으로 along(대각선 방향 위치), across(수직 위치)의 막대 꼭짓점."""
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for dl, dt in ((-length / 2, -thick / 2), (length / 2, -thick / 2), (length / 2, thick / 2), (-length / 2, thick / 2)):
        # 막대의 긴 방향 = 대각선 방향(ca,sa), 쌓는 방향 = 수직(-sa,ca)
        u = across + dl     # 대각선 방향 위치
        v = along + dt      # 수직 방향 위치
        x = cx + u * ca - v * sa
        y = cy + u * sa + v * ca
        pts.append((x, y))
    return pts


def draw_flag(width=1200, color=False, lw=None):
    S = 4                                   # 슈퍼샘플링
    pw = int(width * S)
    ph = int(pw * H / W)
    k = pw / W
    img = Image.new("RGB", (pw, ph), "white")
    d = ImageDraw.Draw(img)
    lw = int((lw or width / 150) * S)
    cx, cy = W / 2 * k, H / 2 * k
    # 외곽 사각형
    d.rectangle([lw, lw, pw - lw, ph - lw], outline="black", width=lw)
    # 태극
    R = CIRCLE_R * k
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline="black", width=lw)
    # S자 곡선: 왼쪽 점에서 (R/2 반지름 반원, 아래로 볼록) → 중심 → (R/2 반지름 반원, 위로 볼록) → 오른쪽 점
    pts = []
    for i in range(0, 181):
        t = math.radians(180 - i)           # 왼쪽 (-R,0) → 중심 (0,0), 아래로
        pts.append((cx - R / 2 + R / 2 * math.cos(t), cy + R / 2 * math.sin(t)))
    for i in range(0, 181):
        t = math.radians(180 + i)           # 중심 → 오른쪽 (R,0), 위로
        pts.append((cx + R / 2 + R / 2 * math.cos(t), cy + R / 2 * math.sin(t)))
    if color:
        # 위쪽 빨강, 아래쪽 파랑 (검수용)
        d.pieslice([cx - R, cy - R, cx + R, cy + R], 180, 360, fill=(205, 46, 58))
        d.pieslice([cx - R, cy - R, cx + R, cy + R], 0, 180, fill=(0, 71, 160))
        r2 = R / 2
        # 왼쪽 아래 볼록(빨강), 오른쪽 위 볼록(파랑)
        d.pieslice([cx - R, cy - r2, cx, cy + r2], 0, 180, fill=(205, 46, 58))
        d.pieslice([cx, cy - r2, cx + R, cy + r2], 180, 360, fill=(0, 71, 160))
        d.ellipse([cx - R, cy - R, cx + R, cy + R], outline="black", width=lw)
    d.line(pts, fill="black", width=lw, joint="curve")
    # 괘
    ang_base = math.atan2(H / 2, W / 2)
    for name, (sx, sy, lines) in TRIGRAMS.items():
        ang = math.atan2(sy * H / 2, sx * W / 2)    # 모서리 방향 (대각선)
        tcx = cx + sx * DIST * math.cos(ang_base) * k
        tcy = cy + sy * DIST * math.sin(ang_base) * k
        for i, solid in enumerate(lines):
            along = (i - 1) * (BAR_T + GAP)         # 대각선 방향으로 쌓기
            segs = [(0.0, BAR_LEN)] if solid else [(-BAR_LEN * 0.27, BAR_LEN * 0.44), (BAR_LEN * 0.27, BAR_LEN * 0.44)]
            for offs, ln in segs:
                poly = _poly_bar(tcx, tcy, ang, along * k, offs * k, ln * k, BAR_T * k)
                d.polygon(poly, fill=("black" if color else "white"), outline="black", width=lw)
    return img.resize((width, int(width * H / W)), Image.LANCZOS)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "taegeukgi_line.png"
    w = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 1200
    draw_flag(w, color="--color" in sys.argv).save(out)
    print(out)
