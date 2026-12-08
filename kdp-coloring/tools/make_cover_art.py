#!/usr/bin/env python3
"""앞/뒤표지 이미지 합성기 → cover/front.png, cover/back.png 생성 후 build_cover.py 로 PDF.

사용: python3 tools/make_cover_art.py world/usa --art cover/art.png \
        --title "Kapi's World Trip" --subtitle "USA" --thumbs 05 14 25 46
- art: 정사각 컬러 일러스트(위쪽 1/3 하늘 비움). 글자는 AI가 아니라 여기서 넣는다.
- 크기: 2588 x 2625 px (8.625" x 8.75", 블리드 포함 @300DPI)
"""
import argparse
import os

from PIL import Image, ImageDraw, ImageFont, ImageOps

BADGE_LEFT = False
NO_BADGE = False
W, H = 2588, 2625
BLEED = 38            # 0.125"
SAFE = BLEED + 75     # 재단선 안쪽 0.25"
FONT_B = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FONT_R = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
BLURB = [
    "A Storybook Coloring Book",
    "",
    "Four snack friends take Kapi the capybara and his twin",
    "sister Coco home to Korea, with taekwondo cabbage Bechu!",
    "Visit Seoul's palace, cook kimchi, then travel to",
    "Gyeongju, Busan and Jeju Island and more.",
]
FEATURES = "COLOR  \u00b7  READ  \u00b7  ANSWER!"
FEATURES2 = "On every page: read the story, answer a friend's question, then color!"
BULLETS = [
    "- 50 big coloring pages with simple, bold lines",
    "- A short story on every page (the hint is inside!)",
    "- \"Friends Ask!\" questions about Korea to answer",
    "- An answer key on the last page",
    "- A Korea map and flag to color",
    "- Single-sided pages: no bleed-through",
]


BLURB_EN = [
    "A Storybook Coloring Book",
    "",
    "Kapi the capybara, his twin sister Coco and their snack",
    "friends fly to England, where roast-beef girl Roasty joins",
    "the fun! Ride a red double-decker bus, meet Big Ben,",
    "enjoy afternoon tea, then take a train to France.",
]
BULLETS_EN = [
    "- 50 big coloring pages with simple, bold lines",
    "- A short story on every page (the hint is inside!)",
    "- \"Friends Ask!\" questions about England to answer",
    "- An answer key on the last page",
    "- A Union Jack flag page to color",
    "- Single-sided pages: no bleed-through",
]


def font(path, size):
    return ImageFont.truetype(path, size)


def outlined(d, xy, text, f, fill, stroke, sw, anchor="mm"):
    d.text(xy, text, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke, anchor=anchor)


def fit_text(d, text, path, max_w, start):
    s = start
    while d.textlength(text, font=font(path, s)) > max_w and s > 20:
        s -= 4
    return font(path, s)


def front(art, title, subtitle, out, lettered=False):
    img = ImageOps.fit(Image.open(art).convert("RGB"), (W, H), Image.LANCZOS)
    d = ImageDraw.Draw(img)
    if lettered:  # 제목이 그림에 이미 그려진 경우: 재단 때 잘리지 않도록 안전선 안에 넣는다
        return framed(art, out)
    inner = W - 2 * SAFE
    ft = fit_text(d, title, FONT_B, inner if not BADGE_LEFT else int(inner * 0.84), 260)
    outlined(d, ((W // 2) if not BADGE_LEFT else SAFE + 20 + int(d.textlength(title, font=ft) / 2), SAFE + 190), title, ft, "#FFD93D", "#1E2A5A", 18)
    if NO_BADGE:                     # 국가명이 그림 속 간판에 이미 들어간 경우
        img.save(out, dpi=(300, 300))
        return
    # 국가 배지
    fs = font(FONT_B, 130)
    tw = d.textlength(subtitle, font=fs)
    cx = W // 2 if not BADGE_LEFT else SAFE + 60 + tw / 2 + 70     # 가운데 인물 얼굴을 가리지 않게 왼쪽 정렬 옵션
    bx0, by0 = cx - tw / 2 - 70, SAFE + 360
    d.rounded_rectangle([bx0, by0, cx + tw / 2 + 70, by0 + 190], 95, fill="#E63946", outline="white", width=12)
    d.text((cx, by0 + 95), subtitle, font=fs, fill="white", anchor="mm")
    img.save(out, dpi=(300, 300))   # 하단 띠 없음


def band(img, d, out):
    # 하단 띠
    fb = font(FONT_R, 78)
    line = "A Storybook Coloring Book  ·  Ages 4-14"
    y = H - SAFE - 70
    tw = d.textlength(line, font=fb)
    d.rounded_rectangle([W / 2 - tw / 2 - 60, y - 70, W / 2 + tw / 2 + 60, y + 70], 70, fill="white", outline="#1E2A5A", width=8)
    d.text((W // 2, y), line, font=fb, fill="#1E2A5A", anchor="mm")
    img.save(out, dpi=(300, 300))


def framed(art, out):
    """앞표지: 그림 전체를 재단선 안쪽 0.25\" 안전 영역에 넣고, 바깥은 같은 그림을 흐리게 깔아 블리드를 채운다.
    앞표지 반쪽 기준 좌표: 왼쪽 = 책등(블리드 없음), 위·아래·오른쪽 = 블리드 0.125\"."""
    from PIL import ImageFilter
    src = Image.open(art).convert("RGB")
    bg = ImageOps.fit(src, (W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(40))
    bg = Image.blend(bg, Image.new("RGB", (W, H), "white"), 0.35)
    x0, y0 = 75, BLEED + 75                    # 책등 쪽 0.25", 위쪽 블리드+0.25"
    side = min(W - BLEED - 75 - x0, H - 2 * (BLEED + 75))
    x0 = x0 + (W - BLEED - 75 - x0 - side) // 2
    pic = ImageOps.fit(src, (side, side), Image.LANCZOS)
    m = Image.new("L", (side, side), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, side, side], 60, fill=255)
    d = ImageDraw.Draw(bg)
    d.rounded_rectangle([x0 - 14, y0 - 14, x0 + side + 14, y0 + side + 14], 72, fill="white")
    bg.paste(pic, (x0, y0), m)
    bg.save(out, dpi=(300, 300))


def back(book, thumbs, out, color="#BDE0FE"):
    global BLURB, BULLETS
    if "england" in book:
        BLURB, BULLETS = BLURB_EN, BULLETS_EN
    img = Image.new("RGB", (W, H), color)
    d = ImageDraw.Draw(img)
    x0 = SAFE + 40
    d.text((x0, SAFE + 40), "Color, read and travel!", font=font(FONT_B, 120), fill="#1E2A5A")
    d.rounded_rectangle([W - SAFE - 620, SAFE + 30, W - SAFE - 40, SAFE + 170], 70, fill="#E63946")
    d.text((W - SAFE - 330, SAFE + 100), "Ages 4-14", font=font(FONT_B, 80), fill="white", anchor="mm")
    fb, y = font(FONT_R, 62), SAFE + 230
    for ln in BLURB:
        d.text((x0, y), ln, font=fb, fill="#1E2A5A")
        y += 84
    y += 30
    for ln in BULLETS:
        d.text((x0, y), ln, font=fb, fill="#1E2A5A")
        y += 84
    barcode_top, barcode_left = H - BLEED - 75 - 360, W - 75 - 600
    bottom_text_top = H - BLEED - 75 - 150 - 170
    # 색칠 예시(cover/color/NN.png, tools/colorize.py)가 있으면 첫 번째 것을 흑백 → 컬러 한 쌍으로 크게
    # (모든 캐릭터가 나오는 장면을 thumbs 맨 앞에 두면 뒤표지에 7명이 모두 나온다)
    ex = [n for n in thumbs if os.path.exists(os.path.join(book, "cover", "color", f"{n}.png"))]
    if ex:
        d.text((x0, y + 20), "Black & white pages -> your colors!", font=font(FONT_B, 64), fill="#E63946")
        y += 100
        t = min(760, bottom_text_top - 30 - (y + 40), (barcode_left - 40 - x0 - 140) // 2)
        srcs = [os.path.join(book, "pages", f"{ex[0]}.png"), os.path.join(book, "cover", "color", f"{ex[0]}.png")]
        gap = 140
    else:
        t = min(480, (W - 75 - x0 - 3 * 34) // 4, barcode_top - 50 - (y + 40))
        srcs = [os.path.join(book, "pages", f"{n}.png") for n in thumbs[:4]]
        gap = 34
    py_ = y + 40 + max(0, (bottom_text_top - 30 - (y + 40) - t) // 2)
    for i, src in enumerate(srcs):
        p = Image.open(src).convert("RGB").resize((t, t), Image.LANCZOS)
        px_ = x0 + i * (t + gap)
        d.rounded_rectangle([px_ - 10, py_ - 10, px_ + t + 10, py_ + t + 10], 30, fill="white")
        img.paste(p, (px_, py_))
    if ex:  # 흑백 → 컬러 화살표
        ax, ay = x0 + t + 25, py_ + t // 2
        d.polygon([(ax, ay - 22), (ax + 60, ay - 22), (ax + 60, ay - 50), (ax + 95, ay), (ax + 60, ay + 50), (ax + 60, ay + 22), (ax, ay + 22)], fill="#E63946")
    right = x0 + len(srcs) * t + (len(srcs) - 1) * gap + 10
    assert right < barcode_left or py_ + t + 10 < barcode_top, "미리보기가 바코드 자리와 겹칩니다"
    # 맨 아래 왼쪽(바코드 자리 옆): 책 사용법 2줄 + COLOR · READ · ANSWER 띠
    f1 = font(FONT_B, 104)
    bw = d.textlength(FEATURES, font=f1) + 100
    by1 = H - BLEED - 75
    by0 = by1 - 150
    fu = font(FONT_B, 58)
    d.text((x0, by0 - 160), "On every page: read the story,", font=fu, fill="#1E2A5A")
    d.text((x0, by0 - 90), "answer a friend's question, then color!", font=fu, fill="#1E2A5A")
    d.rounded_rectangle([x0, by0, x0 + bw, by1], 75, fill="white", outline="#E63946", width=10)
    d.text((x0 + bw / 2, by0 + 75), FEATURES, font=f1, fill="#E63946", anchor="mm")
    assert x0 + bw < W - 75 - 600, "띠가 바코드 자리와 겹칩니다"
    assert y + 40 + t + 10 < by0 - 170, "미리보기와 아래 띠가 겹칩니다"
    img.save(out, dpi=(300, 300))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("book")
    ap.add_argument("--art", required=True)
    ap.add_argument("--title", default="Kapi's World Trip")
    ap.add_argument("--subtitle", default="USA")
    ap.add_argument("--lettered", action="store_true", help="제목이 그림 안에 그려진 표지")
    ap.add_argument("--thumbs", nargs="*", default=["13", "14", "27", "05"])
    ap.add_argument("--badge-left", action="store_true")
    ap.add_argument("--no-badge", action="store_true")
    a = ap.parse_args()
    global BADGE_LEFT
    BADGE_LEFT = a.badge_left
    global NO_BADGE
    NO_BADGE = a.no_badge
    cdir = os.path.join(a.book, "cover")
    os.makedirs(cdir, exist_ok=True)
    front(os.path.join(a.book, a.art), a.title, a.subtitle, os.path.join(cdir, "front.png"), a.lettered)
    back(a.book, a.thumbs, os.path.join(cdir, "back.png"))
    print("완료: cover/front.png, cover/back.png → 이제 build_cover.py 실행")


if __name__ == "__main__":
    main()
