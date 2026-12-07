#!/usr/bin/env python3
"""나라 색칠 지도 생성기 (Natural Earth 10m, 퍼블릭 도메인 데이터).

사용: python3 tools/make_map.py world/usa
- 입력: <book>/map.json
    {"iso": "USA", "title": "Kapi's USA Map",
     "bbox": [-125, 24, -66, 50],            # 본토 범위 (경도/위도)
     "insets": [{"name": "Alaska", "bbox": [-170, 51, -129, 72]}, ...],
     "pins": [{"n": 1, "lon": -74.04, "lat": 40.69, "label": "New York: Statue of Liberty"}, ...],
     "regions": true,     # 주·도 경계(Texas 등)와 이름 — 칸에 들어가면 이름, 좁으면 약자, 더 좁으면 생략
     "cities": 12,        # 인구 상위 도시 점·이름 (Chicago 등), 핀과 겹치면 생략
     "region_abbr": true, # 좁은 주는 약자(TX) — 약자가 낯선 나라는 false
     "extra": [{"name": "Dokdo", "lon": 131.87, "lat": 37.24}],
     "mountains": [{"name": "Hallasan", "lon": 126.53, "lat": 33.36}],
     "region_outside": ["Vermont"],  # 작은 주·섬: 바깥에 이름 + 지시선
     "flag": {"code": "us", "colors": "red, white, blue"}}  # 빈 모서리에 자동 배치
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
FONT_B = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts", "Fredoka-600.ttf")   # 어린이용 둥근 글씨체
FONT_R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts", "Fredoka-500.ttf")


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


def _rings(shape):
    parts = list(shape.parts) + [len(shape.points)]
    return [shape.points[parts[i]:parts[i + 1]] for i in range(len(parts) - 1)]


def load_regions(iso):
    r = shapefile.Reader(os.path.join(DATA, "ne_10m_admin_1_states_provinces"))
    out = []
    for sr in r.iterShapeRecords():
        rec = sr.record
        if rec["adm0_a3"] == iso:
            out.append({"name": rec["name"], "abbr": rec["postal"] or "", "lon": rec["longitude"],
                        "lat": rec["latitude"], "rings": _rings(sr.shape)})
    return out


def load_cities(iso, n):
    r = shapefile.Reader(os.path.join(DATA, "ne_10m_populated_places_simple"))
    cs = [rec for rec in r.iterRecords() if rec["adm0_a3"] == iso]
    cs.sort(key=lambda c: -c["pop_max"])
    return [{"name": c["name"], "lon": c["longitude"], "lat": c["latitude"], "cap": c["adm0cap"] == 1} for c in cs[:n]]


def pip(x, y, poly):
    c = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi:
            c = not c
        j = i
    return c


class Spots:
    """라벨끼리 겹치지 않게 차지한 사각형 기록."""
    def __init__(self):
        self.r = []

    def free(self, b, pad=6):
        return all(b[2] + pad < o[0] or b[0] - pad > o[2] or b[3] + pad < o[1] or b[1] - pad > o[3] for o in self.r)

    def take(self, b):
        self.r.append(b)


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
    flag_box = None
    if fl:
        fw = fl.get("w", 480)
        fimg = flag_line(fl["code"], fw)
        fh = fimg.height + 60
        cands = []
        if cfg.get("insets"):
            cands.append((ix + 40, map_box[3] - fh))
        for cx in (map_box[0], map_box[2] - fw):
            for cy in (map_box[3] - fh, map_box[1]):
                cands.append((cx, cy))
        gray = img.convert("L")
        def ink(c):  # 그 자리에 이미 그려진 선의 양 → 가장 빈 곳 선택
            reg = gray.crop((int(c[0]) - 20, int(c[1]) - 20, int(c[0] + fw) + 20, int(c[1] + fh) + 20))
            return sum(reg.histogram()[:128])
        fx, fy = min(cands, key=ink)
        fx, fy = int(fx), int(fy)
        img.paste(fimg, (fx, fy))
        cap, fcap = "Color the flag: " + fl["colors"], ImageFont.truetype(FONT_R, 38)
        half = d.textlength(cap, font=fcap) / 2
        cx = min(max(fx + fw / 2, 50 + half), S - 50 - half)  # 글자가 종이 밖으로 나가지 않게
        d.text((cx, fy + fimg.height + 32), cap, font=fcap, fill="black", anchor="mm")
        flag_box = (fx - 10, fy - 10, fx + fw + 10, fy + fh)
    sp = Spots()
    if flag_box:
        sp.take(flag_box)
    for e in cfg.get("extra", []):  # 지도 데이터에서 너무 작아 빠지는 섬 등 (예: Dokdo)
        x, y = pj(e["lon"], e["lat"])
        d.ellipse((x - 9, y - 9, x + 9, y + 9), fill="white", outline="black", width=5)
        fe = ImageFont.truetype(FONT_B, 32)
        tw = d.textlength(e["name"], font=fe)
        d.text((x, y + 36), e["name"], font=fe, fill="black", anchor="mm")
        sp.take((x - tw / 2, y - 12, x + tw / 2, y + 56))
    for p in pins:
        x, y = pj(p["lon"], p["lat"])
        sp.take((x - 40, y - 40, x + 40, y + 40))
    lo0, la0, lo1, la1 = cfg["bbox"]
    inside = lambda lo, la: lo0 <= lo <= lo1 and la0 <= la <= la1
    if cfg.get("regions"):
        regs = [g for g in load_regions(cfg["iso"]) if inside(g["lon"], g["lat"])]
        for g in regs:  # 얇은 주 경계선
            for ring in g["rings"]:
                pts = [pj(x, y) for x, y in ring]
                if len(pts) > 2:
                    d.line(pts + [pts[0]], fill="black", width=3)
        for ring in rings:  # 해안선·국경은 다시 굵게
            if any(inside(x, y) for x, y in ring):
                pts = [pj(x, y) for x, y in ring]
                xs, ys = [q[0] for q in pts], [q[1] for q in pts]
                if len(pts) > 2 and (max(xs) - min(xs) >= 12 or max(ys) - min(ys) >= 12):
                    d.line(pts + [pts[0]], fill="black", width=9, joint="curve")
    for mt in cfg.get("mountains", []):  # 산: 눈 덮인 삼각 아이콘 + 빈 곳에 이름
        x, y = pj(mt["lon"], mt["lat"])
        w, h = 46, 40
        d.polygon([(x - w, y + h / 2), (x, y - h), (x + w, y + h / 2)], fill="white", outline="black", width=5)
        d.line([(x - w * 0.42, y - h * 0.15), (x - w * 0.18, y - h * 0.32), (x, y - h * 0.12),
                (x + w * 0.2, y - h * 0.32), (x + w * 0.42, y - h * 0.15)], fill="black", width=4)
        sp.take((x - w - 4, y - h - 4, x + w + 4, y + h / 2 + 4))
        fm = ImageFont.truetype(FONT_B, 32)
        tw = d.textlength(mt["name"], font=fm)
        for cx, cy in ((x, y + h / 2 + 28), (x, y - h - 26), (x + w + 14 + tw / 2, y), (x - w - 14 - tw / 2, y),
                       (x, y + h / 2 + 70), (x, y - h - 68)):
            bx = (cx - tw / 2 - 6, cy - 21, cx + tw / 2 + 6, cy + 21)
            if sp.free(bx) and img.crop(tuple(int(v) for v in bx)).convert("L").getextrema()[0] > 128:
                d.text((cx, cy), mt["name"], font=fm, fill="black", anchor="mm")
                sp.take(bx)
                break
    if cfg.get("regions"):  # 주·도 이름 먼저 (도시 이름보다 우선)
        fr = ImageFont.truetype(FONT_R, cfg.get("region_font", 30))
        names = cfg.get("region_names", {})
        skip = set(cfg.get("region_skip", []))
        outs = set(cfg.get("region_outside", []))
        for g in sorted(regs, key=lambda g: (g["name"] in outs, -len(g["rings"][0]))):  # 바깥 이름은 마지막에
            if g["name"] in skip:
                continue
            label = names.get(g["name"], g["name"])
            x, y = pj(g["lon"], g["lat"])
            polys = []
            for ring in g["rings"]:
                q = [pj(a_, b_) for a_, b_ in ring]
                step = max(1, len(q) // 400)  # 판정용으로 점 수 줄이기
                polys.append(q[::step])
            inside_g = lambda px, py: any(pip(px, py, q) for q in polys)
            xs = [q[0] for poly in polys for q in poly]
            ys = [q[1] for poly in polys for q in poly]
            grid = [(gx, gy) for gx in range(int(min(xs)), int(max(xs)), 18) for gy in range(int(min(ys)), int(max(ys)), 18)]
            grid.sort(key=lambda t: (t[0] - x) ** 2 + (t[1] - y) ** 2)
            opts = [label]
            if " " in label or "-" in label:  # 좁은 도는 두 줄로
                sep = " " if " " in label else "-"
                head, tail = label.split(sep, 1)
                opts.append(head + ("" if sep == " " else "-") + "\n" + tail)
            if cfg.get("region_abbr", True) and g["abbr"]:
                opts.append(g["abbr"])
            def crossings(x0, y0, x1, y1):  # 지시선이 넘는 선 개수 (주 안쪽 끝 12px 제외)
                gr = img.convert("L")
                n = max(int(math.hypot(x1 - x0, y1 - y0) / 2), 1)
                cnt, prev = 0, False
                for k in range(n):
                    tx, ty = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
                    if math.hypot(x1 - tx, y1 - ty) < 12:
                        break
                    dark = gr.getpixel((int(tx), int(ty))) < 128
                    cnt += dark and not prev
                    prev = dark
                return cnt

            def clean(bx):  # 그 자리에 이미 그려진 선이 하나도 없어야 함
                return img.crop(tuple(int(v) for v in bx)).convert("L").getextrema()[0] > 128
            done = False
            out_ok = g["name"] in set(cfg.get("region_outside", []))
            for size in (cfg.get("region_font", 30), cfg.get("region_font", 30) - 6, cfg.get("region_font", 30) - 10):
                f2 = ImageFont.truetype(FONT_R, size)
                for t in opts:
                    lines = t.split("\n")
                    tw = max(d.textlength(l, font=f2) for l in lines)
                    th = (size + 8) * len(lines)
                    cand = grid[:2500]
                    if out_ok:  # 작은 섬: 섬 밖 바다 쪽에도 이름 허용
                        cand = cand + sorted(((gx, gy) for gx in range(int(min(xs)) - 420, int(max(xs)) + 420, 16)
                                              for gy in range(int(min(ys)) - 260, int(max(ys)) + 260, 16)),
                                             key=lambda t_: (t_[0] - x) ** 2 + (t_[1] - y) ** 2)
                    for cx, cy in cand:
                        bx = (cx - tw / 2 - 6, cy - th / 2 - 4, cx + tw / 2 + 6, cy + th / 2 + 4)
                        if bx[0] < map_box[0] or bx[2] > map_box[2]:
                            continue
                        inside_ok = all(inside_g(px, py) for px in (bx[0], cx, bx[2]) for py in (bx[1], cy, bx[3]))
                        if not inside_ok and out_ok:
                            side = cfg.get("outside_side")
                            if side == "east" and bx[0] < x + 20:
                                continue
                            ex = min(max(x, bx[0]), bx[2])
                            ey = min(max(y, bx[1]), bx[3])
                            if crossings(ex, ey, x, y) > cfg.get("leader_cross", 2):
                                continue
                        if (inside_ok or out_ok) and sp.free(bx) and clean(bx):
                            ex = min(max(x, bx[0]), bx[2])
                            ey = min(max(y, bx[1]), bx[3])
                            if not inside_ok and math.hypot(ex - x, ey - y) > 70:  # 멀리 떨어진 바깥 이름만 지시선
                                d.line([(ex, ey), (x, y)], fill="black", width=3)
                                d.ellipse((x - 5, y - 5, x + 5, y + 5), fill="black")
                            d.multiline_text((cx, cy), t, font=f2, fill="black", anchor="mm", align="center", spacing=4)
                            sp.take(bx)
                            done = True
                            break
                    if done:
                        break
                if done:
                    break
            if not done:
                print("  이름 못 넣음:", label)
    cities = load_cities(cfg["iso"], cfg.get("cities", 0)) if cfg.get("cities") else []
    fc = ImageFont.truetype(FONT_B, 32)
    for c in cities:
        if not inside(c["lon"], c["lat"]):
            continue
        x, y = pj(c["lon"], c["lat"])
        tw = d.textlength(c["name"], font=fc)
        dot = (x - 11, y - 11, x + 11, y + 11)
        off = 18
        if not sp.free(dot, 30):
            if not c["cap"]:
                continue
            off = 46  # 수도가 명소 핀과 겹치면 점 없이 핀 옆에 이름만
            dot = None
        for lb in ((x + off, y - 20, x + off + tw, y + 20), (x - off - tw, y - 20, x - off, y + 20),
                   (x - tw / 2, y + off, x + tw / 2, y + off + 40), (x - tw / 2, y - off - 40, x + tw / 2, y - off)):
            if sp.free(lb):
                break
        else:
            continue
        if dot:
            d.ellipse(dot, fill="black")
            if c["cap"]:
                d.ellipse((x - 19, y - 19, x + 19, y + 19), outline="black", width=4)
            sp.take(dot)
        d.rounded_rectangle((lb[0] - 4, lb[1] + 2, lb[2] + 4, lb[3] - 2), 8, fill="white")
        d.text((lb[0], (lb[1] + lb[3]) / 2), c["name"], font=fc, fill="black", anchor="lm")
        sp.take(lb)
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
