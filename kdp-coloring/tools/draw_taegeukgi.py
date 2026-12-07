#!/usr/bin/env python3
"""대한민국 태극기 선화를 공식 도형으로 그린다 (AI 그림은 건곤감리를 틀리므로 직접 합성).

  python3 tools/draw_taegeukgi.py out.png [width_px] [--color] [--transparent]

기하는 Wikimedia Commons 의 Flag_of_South_Korea.svg(공식 구성도 기준)를 그대로 옮긴 것이다.
  좌표 단위: 깃발 144 x 96 (가로 3 : 세로 2), 중심이 원점.
  태극 반지름 24, 전체를 atan(2/3)=33.69° 기울여 대각선을 따른다.
  괘: 막대 길이 24, 두께 4, 막대 사이 간격 2 (중심 간격 6), 괘 중심은 중심에서 44 떨어진 대각선 위.
  막대의 긴 방향은 대각선에 '수직'이고, 세 줄은 대각선 방향(중심에서 바깥쪽)으로 쌓인다.
  끊긴 막대는 가운데 2만큼 비운다.
배치(정면):
  왼쪽 위 = 건(☰, 세 줄 모두 이어짐)    오른쪽 위 = 감(☵, 끊김-이어짐-끊김)
  왼쪽 아래 = 리(☲, 이어짐-끊김-이어짐)  오른쪽 아래 = 곤(☷, 세 줄 모두 끊김)
색칠용 선화에서는 막대와 태극을 외곽선만 그리고 속은 비운다(--color 면 검수용 채움).
"""
import math, sys
from PIL import Image, ImageDraw

W, H = 144.0, 96.0
THETA = math.atan2(2, 3)            # 33.69도
R = 24.0
BAR_LEN, BAR_T, STEP = 24.0, 4.0, 6.0
# (회전 각도 부호, 중심 쪽 방향 부호, 세 줄(안쪽→바깥쪽이 아니라 -x→+x 순서), 이어짐 여부)
# 공식 SVG: 회전 +θ 그룹은 x=-50,-44,-38(건) 와 x=38,44,50(곤), 회전 -θ 그룹은 x=-50,-44,-38(리) 와 x=38,44,50(감)
GROUPS = [
    (+THETA, -44.0, (True, True, True)),     # 건: 왼쪽 위
    (+THETA, +44.0, (False, False, False)),  # 곤: 오른쪽 아래
    (-THETA, -44.0, (True, False, True)),    # 리: 왼쪽 아래
    (-THETA, +44.0, (False, True, False)),   # 감: 오른쪽 위
]


def _rot(x, y, a):
    c, s = math.cos(a), math.sin(a)
    return x * c - y * s, x * s + y * c


def draw_flag(width=1200, color=False, lw=None, transparent=False):
    S = 4
    pw = int(width * S)
    k = pw / W
    ph = int(round(H * k))
    bg = (255, 255, 255, 0 if transparent else 255)
    img = Image.new("RGBA", (pw, ph), bg)
    d = ImageDraw.Draw(img)
    lw = max(1, int((lw or width / 150) * S))
    cx, cy = pw / 2, ph / 2

    def P(x, y):
        return cx + x * k, cy + y * k

    d.rectangle([lw // 2, lw // 2, pw - lw // 2 - 1, ph - lw // 2 - 1], outline="black", width=lw)
    # 태극 (원 + S자), 전체를 THETA 만큼 회전
    pts_circle = [P(*_rot(R * math.cos(math.radians(t)), R * math.sin(math.radians(t)), THETA))
                  for t in range(0, 361)]
    if color:
        red, blue = (205, 46, 58), (0, 71, 160)
        top = [P(*_rot(R * math.cos(math.radians(a)), -R * math.sin(math.radians(a)), THETA)) for a in range(0, 181)]
        bot = [P(*_rot(R * math.cos(math.radians(a)), R * math.sin(math.radians(a)), THETA)) for a in range(0, 181)]
        d.polygon(top, fill=red)
        d.polygon(bot, fill=blue)
        r2 = R / 2
        left = [P(*_rot(-r2 + r2 * math.cos(math.radians(a)), r2 * math.sin(math.radians(a)), THETA)) for a in range(0, 181)]
        right = [P(*_rot(r2 + r2 * math.cos(math.radians(a)), -r2 * math.sin(math.radians(a)), THETA)) for a in range(0, 181)]
        d.polygon(left, fill=red)
        d.polygon(right, fill=blue)
    d.line(pts_circle, fill="black", width=lw, joint="curve")
    s = []
    for i in range(0, 181):               # (-R,0) -> (0,0), 아래로 볼록
        t = math.radians(180 - i)
        s.append(P(*_rot(-R / 2 + R / 2 * math.cos(t), R / 2 * math.sin(t), THETA)))
    for i in range(0, 181):               # (0,0) -> (R,0), 위로 볼록
        t = math.radians(180 + i)
        s.append(P(*_rot(R / 2 + R / 2 * math.cos(t), R / 2 * math.sin(t), THETA)))
    d.line(s, fill="black", width=lw, joint="curve")
    # 괘: 회전 전 좌표에서 x = 중심±(44-6, 44, 44+6), 막대는 세로(y -12..12)
    for sign, x0, lines in GROUPS:
        for i, solid in enumerate(lines):
            x = x0 + (i - 1) * STEP
            segs = [(-12.0, 12.0)] if solid else [(-12.0, -1.0), (1.0, 12.0)]
            for y0, y1 in segs:
                quad = [(x - BAR_T / 2, y0), (x + BAR_T / 2, y0), (x + BAR_T / 2, y1), (x - BAR_T / 2, y1)]
                poly = [P(*_rot(px, py, sign)) for px, py in quad]
                d.polygon(poly, fill=("black" if color else (255, 255, 255, 255)), outline="black", width=lw)
    return img.resize((width, int(round(width * H / W))), Image.LANCZOS)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "taegeukgi_line.png"
    w = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 1200
    draw_flag(w, color="--color" in sys.argv, transparent="--transparent" in sys.argv).save(out)
    print(out)
