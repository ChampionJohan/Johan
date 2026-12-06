#!/usr/bin/env python3
"""나라 색칠 지도 생성기 (Natural Earth 10m, 퍼블릭 도메인 데이터).

사용: python3 tools/make_map.py world/usa
- 입력: <book>/map.json
    {"iso": "USA", "title": "Kapi's USA Map",
     "bbox": [-125, 24, -66, 50],            # 본토 범위 (경도/위도)
     "insets": [{"name": "Alaska", "bbox": [-170, 51, -129, 72]}, ...],
     "pins": [{"n": 1, "lon": -74.04, "lat": 40.69, "label": "New York: Statue of Liberty"}, ...]}
- 출력: <book>/pages/map.png (2250x2250, 흑백 선화) — 이웃 나라 국경은 그리지 않음
"""
import json
import math
import os
import sys
import urllib.request

import io

import cairosvg
import shapefile  # pyshp
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data", "ne")
URL = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/10m_cultural/ne_10m_admin_0_countries."
S = 2250
FONT_B = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FONT_R = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"


def load_shapes(iso):
    os.makedirs(DATA, exist_ok=True)
    for e in ("shp", "shx", "dbf"):
        p = os.path.join(DATA, "c." + e)
        if not os.path.exists(p):
            urllib.request.urlretrieve(URL + e, p)
    r = shapefile.Reader(os.path.join(DATA, "c"))
    names = [f[0] for f in r.fields[1:]]
    key = "ADM0_A3" if "ADM0_A3" in names else "ISO_A3"
    for sr in r.iterShapeRecords():
        if sr.record[key] == iso:
            s = sr.shape
            parts = list(s.parts) + [len(s.points)]
            return [s.points[parts[i]:parts[i + 1]] for i in range(len(parts) - 1)]
    sys.exit(f"나라 코드 없음: {iso}")


def projector(bbox, box):
    """간단한 등장방형 투영(위도 보정). box = (x0, y0, x1, y1) 픽셀."""
    lo0, la0, lo1, la1 = bbox
    k = math.cos(math.radians((la0 + la1) / 2))
    w, h = (lo1 - lo0) * k, la1 - la0
    bw, bh = box[2] - box[0], box[3] - box[1]
    sc = min(bw / w, bh / h)
    ox = box[0] + (bw - w * sc) / 2
    oy = box[1] + (bh - h * sc) * 0.25  # 남는 세로 공간은 아래(삽입 지도 자리)로
    return lambda lo, la: (ox + (lo - lo0) * k * sc, oy + (la1 - la) * sc)


def draw_country(d, rings, bbox, box, width):
    pj = projector(bbox, box)
    lo0, la0, lo1, la1 = bbox
    for ring in rings:
        if not any(lo0 <= x <= lo1 and la0 <= y <= la1 for x, y in ring):
            continue
        pts = [pj(x, y) for x, y in ring]
        xs, ys = [q[0] for q in pts], [q[1] for q in pts]
        if max(xs) - min(xs) < 12 and max(ys) - min(ys) < 12:  # 색칠 못 할 작은 섬 생략
            continue
        if len(pts) > 2:
            d.polygon(pts, fill="white", outline="black", width=width)
    return pj


FLAG_URL = "https://raw.githubusercontent.com/lipis/flag-icons/main/flags/4x3/{}.svg"  # MIT


def flag_line(code, w):
    """국기 SVG → 색 경계선만 남긴 흑백 선화."""
    from PIL import ImageChops, ImageFilter, ImageOps
    p = os.path.join(DATA, "..", "flags", code + ".svg")
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        urllib.request.urlretrieve(FLAG_URL.format(code), p)
    im = Image.open(io.BytesIO(cairosvg.svg2png(url=p, output_width=w * 2))).convert("RGB")
    q = im.quantize(colors=8).convert("RGB")
    a = ImageChops.difference(q, ImageChops.offset(q, 1, 0)).convert("L")
    b = ImageChops.difference(q, ImageChops.offset(q, 0, 1)).convert("L")
    e = ImageChops.lighter(a, b).point(lambda v: 255 if v > 30 else 0).filter(ImageFilter.MaxFilter(7))
    out = ImageOps.invert(e).convert("RGB").resize((w, w * 3 // 4), Image.LANCZOS)
    ImageDraw.Draw(out).rectangle([0, 0, out.width - 1, out.height - 1], outline="black", width=6)
    return out


def pin(d, xy, n, r=34):
    x, y = xy
    d.ellipse([x - r, y - r, x + r, y + r], fill="white", outline="black", width=7)
    d.text((x, y + 1), str(n), font=ImageFont.truetype(FONT_B, 40), fill="black", anchor="mm")


def main():
    book = sys.argv[1]
    cfg = json.load(open(os.path.join(book, "map.json"), encoding="utf-8"))
    rings = load_shapes(cfg["iso"])
    img = Image.new("RGB", (S, S), "white")
    d = ImageDraw.Draw(img)
    d.text((S // 2, 110), cfg["title"], font=ImageFont.truetype(FONT_B, 110), fill="black", anchor="mm")
    pins = cfg["pins"]
    legend_h = 70 * ((len(pins) + 1) // 2) + 60
    map_box = (90, 220, S - 90, S - legend_h - 40)
    pj = draw_country(d, rings, cfg["bbox"], map_box, 9)
    # 작은 삽입 지도 (알래스카·하와이 등): 왼쪽 아래
    ix = map_box[0]
    for ins in cfg.get("insets", []):
        bw = ins.get("w", 420)
        ibox = (ix, map_box[3] - bw * 0.75, ix + bw, map_box[3])
        d.rectangle(ibox, outline="black", width=4)
        draw_country(d, rings, ins["bbox"], (ibox[0] + 15, ibox[1] + 15, ibox[2] - 15, ibox[3] - 50), 6)
        d.text(((ibox[0] + ibox[2]) / 2, ibox[3] - 25), ins["name"], font=ImageFont.truetype(FONT_R, 36), fill="black", anchor="mm")
        ix += bw + 30
    fl = cfg.get("flag")  # {"code": "us", "colors": "red, white, blue"}
    if fl:
        fw = fl.get("w", 480)
        fimg = flag_line(fl["code"], fw)
        fx, fy = ix + 40, map_box[3] - fimg.height - 50  # 삽입 지도 오른쪽
        img.paste(fimg, (fx, fy))
        d.text((fx + fw / 2, fy + fimg.height + 32), "Color the flag: " + fl["colors"],
               font=ImageFont.truetype(FONT_R, 38), fill="black", anchor="mm")
    for p in pins:
        pin(d, pj(p["lon"], p["lat"]), p["n"])
    # 범례 2열
    f = ImageFont.truetype(FONT_R, 44)
    y0 = S - legend_h
    d.line([90, y0 - 20, S - 90, y0 - 20], fill="black", width=4)
    col_w = (S - 180) // 2
    for i, p in enumerate(pins):
        cx = 90 + (i % 2) * col_w
        cy = y0 + 30 + (i // 2) * 70
        pin(d, (cx + 34, cy), p["n"], 28)
        d.text((cx + 85, cy), p["label"], font=f, fill="black", anchor="lm")
    out = os.path.join(book, "pages", "map.png")
    img.save(out, dpi=(300, 300))
    print("완료:", out)


if __name__ == "__main__":
    main()
