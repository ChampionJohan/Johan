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

W, H = 2588, 2625
BLEED = 38            # 0.125"
SAFE = BLEED + 75     # 재단선 안쪽 0.25"
FONT_B = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FONT_R = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
BLURB = [
    "A Storybook Coloring Book",
    "",
    "Kapi the capybara and his twin sister Coco welcome",
    "four snack friends from Korea to America!",
    "Visit New York and the White House, make a movie",
    "in Hollywood, camp at the Grand Canyon and more.",
    "",
    "On every page: READ the friends' story, ANSWER",
    "Kapi's question, then COLOR the picture!",
    "",
    "- 50 big coloring pages with simple, bold lines",
    "- A short story on every page (the hint is inside!)",
    "- \"Kapi Asks!\" questions about the USA to answer",
    "- An answer key on the last page",
    "- A USA map and flag to color",
]
FEATURES = "COLOR  ·  READ  ·  ANSWER!"
FEATURES2 = "50 Coloring Pages  ·  Story & Q&A on Every Page  ·  Ages 4-14"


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
    if lettered:  # 제목이 그림에 이미 그려진 경우: 그림 + 아래쪽 '이 책에 무엇이 있나' 띠
        return features(img, d, out)
    inner = W - 2 * SAFE
    ft = fit_text(d, title, FONT_B, inner, 260)
    outlined(d, (W // 2, SAFE + 190), title, ft, "#FFD93D", "#1E2A5A", 18)
    # 국가 배지
    fs = font(FONT_B, 130)
    tw = d.textlength(subtitle, font=fs)
    bx0, by0 = W // 2 - tw / 2 - 70, SAFE + 360
    d.rounded_rectangle([bx0, by0, W - bx0, by0 + 190], 95, fill="#E63946", outline="white", width=12)
    d.text((W // 2, by0 + 95), subtitle, font=fs, fill="white", anchor="mm")
    band(img, d, out)


def band(img, d, out):
    # 하단 띠
    fb = font(FONT_R, 78)
    line = "A Storybook Coloring Book  ·  Ages 4-14"
    y = H - SAFE - 70
    tw = d.textlength(line, font=fb)
    d.rounded_rectangle([W / 2 - tw / 2 - 60, y - 70, W / 2 + tw / 2 + 60, y + 70], 70, fill="white", outline="#1E2A5A", width=8)
    d.text((W // 2, y), line, font=fb, fill="#1E2A5A", anchor="mm")
    img.save(out, dpi=(300, 300))


def features(img, d, out):
    """앞표지 하단: 드로잉·이야기·질문/답이 들어 있음을 독자가 바로 알도록 2줄 띠."""
    f1, f2 = font(FONT_B, 112), font(FONT_R, 62)
    w = max(d.textlength(FEATURES, font=f1), d.textlength(FEATURES2, font=f2)) + 140
    y1 = H - SAFE - 40
    y0 = y1 - 270
    d.rounded_rectangle([W / 2 - w / 2, y0, W / 2 + w / 2, y1], 60, fill="white", outline="#1E2A5A", width=10)
    outlined(d, (W // 2, y0 + 95), FEATURES, f1, "#E63946", "white", 4)
    d.text((W // 2, y0 + 205), FEATURES2, font=f2, fill="#1E2A5A", anchor="mm")
    img.save(out, dpi=(300, 300))


def back(book, thumbs, out, color="#BDE0FE"):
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
    # 속지 미리보기 4장 한 줄 (아래쪽 바코드 자리와 겹치지 않음)
    t = 540
    for i, n in enumerate(thumbs[:4]):
        p = Image.open(os.path.join(book, "pages", f"{n}.png")).convert("RGB").resize((t, t), Image.LANCZOS)
        px_, py_ = x0 + i * (t + 34), y + 60
        d.rounded_rectangle([px_ - 10, py_ - 10, px_ + t + 10, py_ + t + 10], 30, fill="white")
        img.paste(p, (px_, py_))
    img.save(out, dpi=(300, 300))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("book")
    ap.add_argument("--art", required=True)
    ap.add_argument("--title", default="Kapi's World Trip")
    ap.add_argument("--subtitle", default="USA")
    ap.add_argument("--lettered", action="store_true", help="제목이 그림 안에 그려진 표지")
    ap.add_argument("--thumbs", nargs="*", default=["05", "14", "25", "46"])
    a = ap.parse_args()
    cdir = os.path.join(a.book, "cover")
    os.makedirs(cdir, exist_ok=True)
    front(os.path.join(a.book, a.art), a.title, a.subtitle, os.path.join(cdir, "front.png"), a.lettered)
    back(a.book, a.thumbs, os.path.join(cdir, "back.png"))
    print("완료: cover/front.png, cover/back.png → 이제 build_cover.py 실행")


if __name__ == "__main__":
    main()
