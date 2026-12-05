#!/usr/bin/env python3
"""KDP 페이퍼백 표지 PDF 생성기 (8.5 x 8.5, 흰 종이, 흑백 속지 기준).

표지 전체 = 뒤표지 + 책등 + 앞표지 + 바깥쪽 블리드 0.125".
책등 폭 = 페이지 수 x 0.002252" (흰 종이 흑백).

1) 가이드만 만들기:   python3 tools/build_cover.py book1 --pages 106
   → cover/guide.png : 디자인할 때 밑에 깔 안내선 이미지 (300 DPI)
2) 최종 표지 만들기:  cover/front.png, cover/back.png 를 넣고 같은 명령 실행
   → cover.pdf
   front/back 권장 크기: 2588 x 2625 px (8.625" x 8.75" @300DPI, 블리드 포함)
"""
import argparse
import os

from PIL import Image, ImageDraw

DPI = 300
TRIM = 8.5
BLEED = 0.125
PAPER = 0.002252  # 흰 종이, 흑백 인쇄 페이지당 두께(인치)
SAFE = 0.25       # 재단선 안쪽 안전 여백
BARCODE = (2.0, 1.2)


def px(inches):
    return round(inches * DPI)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("book")
    ap.add_argument("--pages", type=int, required=True, help="build_interior.py 가 출력한 총 페이지 수")
    ap.add_argument("--spine-color", default="#F7C6D9")
    a = ap.parse_args()

    spine = a.pages * PAPER
    W = BLEED + TRIM + spine + TRIM + BLEED
    H = BLEED + TRIM + BLEED
    print(f"책등 폭 {spine:.4f}\" / 표지 전체 {W:.4f}\" x {H:.4f}\" ({px(W)} x {px(H)} px)")
    if a.pages < 80:
        print("※ 80페이지 미만: 책등에 글자를 넣을 수 없습니다.")
    else:
        print("※ 책등이 얇으므로 글자는 넣지 않거나 아주 작게(책등 양쪽 0.0625\" 여백) 넣으세요.")

    cdir = os.path.join(a.book, "cover")
    os.makedirs(cdir, exist_ok=True)
    back_x, spine_x, front_x = 0, px(BLEED + TRIM), px(BLEED + TRIM + spine)

    # 가이드 이미지
    g = Image.new("RGB", (px(W), px(H)), "white")
    d = ImageDraw.Draw(g)
    d.rectangle([spine_x, 0, front_x, px(H)], fill="#eeeeee")
    for x in (px(BLEED), px(W - BLEED)):
        d.line([x, 0, x, px(H)], fill="red", width=3)
    for y in (px(BLEED), px(H - BLEED)):
        d.line([0, y, px(W), y], fill="red", width=3)
    for x0, x1 in ((px(BLEED + SAFE), spine_x - px(SAFE)), (front_x + px(SAFE), px(W - BLEED - SAFE))):
        d.rectangle([x0, px(BLEED + SAFE), x1, px(H - BLEED - SAFE)], outline="blue", width=3)
    bx1 = spine_x - px(SAFE)
    by1 = px(H - BLEED - SAFE)
    d.rectangle([bx1 - px(BARCODE[0]), by1 - px(BARCODE[1]), bx1, by1], fill="#ffe08a", outline="black", width=3)
    d.text((bx1 - px(BARCODE[0]) + 20, by1 - px(BARCODE[1]) + 20), "BARCODE AREA (keep empty)", fill="black")
    d.text((px(1), px(1)), "BACK COVER", fill="black")
    d.text((front_x + px(1), px(1)), "FRONT COVER", fill="black")
    d.text((px(1), px(H) - px(0.6)), "red = trim line / blue = safe area (text must stay inside)", fill="red")
    gp = os.path.join(cdir, "guide.png")
    g.save(gp, dpi=(DPI, DPI))
    print(f"가이드: {gp}")

    fp, bp = os.path.join(cdir, "front.png"), os.path.join(cdir, "back.png")
    if not (os.path.exists(fp) and os.path.exists(bp)):
        print("front.png / back.png 가 없어 가이드만 만들었습니다.")
        return

    half = (px(BLEED + TRIM), px(H))
    cover = Image.new("RGB", (px(W), px(H)), a.spine_color)
    cover.paste(Image.open(bp).convert("RGB").resize(half, Image.LANCZOS), (back_x, 0))
    cover.paste(Image.open(fp).convert("RGB").resize(half, Image.LANCZOS), (front_x, 0))
    d = ImageDraw.Draw(cover)
    d.rectangle([bx1 - px(BARCODE[0]), by1 - px(BARCODE[1]), bx1, by1], fill="white")
    out = os.path.join(a.book, "cover.pdf")
    cover.save(out, "PDF", resolution=DPI)
    print(f"완료: {out}  (KDP Cover 업로드용)")


if __name__ == "__main__":
    main()
