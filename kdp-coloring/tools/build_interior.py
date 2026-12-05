#!/usr/bin/env python3
"""KDP 컬러링북 속지 PDF 생성기.

<book>/pages/ 안의 이미지(01.png ~ 40.png, 파일명 순)를
8.5 x 8.5 인치, No bleed, 단면 인쇄(그림 뒷면 공백) PDF로 만듭니다.

구성: 제목 → 저작권 → "This book belongs to" → 공백 → (그림+공백)*N → 색 테스트 → 공백
사용: python3 tools/build_interior.py book1 --title "..." --author "..."
"""
import argparse
import glob
import os
import sys

from PIL import Image, ImageOps
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

TRIM = 8.5 * inch          # 판형 8.5 x 8.5
MARGIN = 0.5 * inch        # KDP 최소 여백(0.375~0.5")보다 넉넉하게
ART = TRIM - 2 * MARGIN    # 그림 영역 7.5"
MIN_PX = 2250              # 7.5" x 300 DPI
EXTS = ("*.png", "*.jpg", "*.jpeg", "*.webp")


def clean_lineart(path):
    """흑백 변환 + 옅은 회색 배경을 흰색으로 정리."""
    img = Image.open(path)
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        bg = Image.new("RGBA", img.size, "white")
        img = Image.alpha_composite(bg, img)
    img = ImageOps.grayscale(img)
    img = ImageOps.autocontrast(img)
    # AI 생성 이미지(약 1264px)는 300DPI에 부족 → 선화는 확대해도 선이 깨지지 않으므로 2배 확대
    if min(img.size) < MIN_PX:
        k = -(-MIN_PX // min(img.size))  # 올림
        img = img.resize((img.size[0] * k, img.size[1] * k), Image.LANCZOS)
    return img.point(lambda p: 255 if p > 225 else (0 if p < 90 else p))


def centered(c, text, y, size, font="Helvetica"):
    c.setFont(font, size)
    c.drawCentredString(TRIM / 2, y, text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("book", help="책 폴더 (예: book1)")
    ap.add_argument("--title", default="Kapi's Korea Trip")
    ap.add_argument("--subtitle", default="Welcome to Korea!")
    ap.add_argument("--author", default="Your Pen Name")
    ap.add_argument("--year", default="2026")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    files = sorted(f for e in EXTS for f in glob.glob(os.path.join(a.book, "pages", e)))
    if not files:
        sys.exit(f"이미지가 없습니다: {a.book}/pages/ 에 01.png ~ 40.png 를 넣어 주세요.")

    out = a.out or os.path.join(a.book, "interior.pdf")
    c = canvas.Canvas(out, pagesize=(TRIM, TRIM))
    c.setTitle(f"{a.title}: {a.subtitle}")
    pages = 0

    def blank():
        nonlocal pages
        c.showPage(); pages += 1

    # 1. 제목
    centered(c, a.title, TRIM * 0.62, 30, "Helvetica-Bold")
    centered(c, a.subtitle, TRIM * 0.54, 20)
    centered(c, a.author, TRIM * 0.25, 14)
    blank()
    # 2. 저작권
    c.setFont("Helvetica", 9)
    for i, line in enumerate([
        f"Copyright (c) {a.year} {a.author}. All rights reserved.",
        "No part of this book may be reproduced in any form without written",
        "permission from the author, except for personal use of the coloring pages.",
        "All characters are original. No affiliation with any food brand.",
    ]):
        c.drawString(MARGIN, MARGIN + 60 - i * 13, line)
    blank()
    # 3. 소유자 페이지
    centered(c, "This Book Belongs To", TRIM * 0.6, 26, "Helvetica-Bold")
    c.setLineWidth(1.5)
    c.line(TRIM * 0.2, TRIM * 0.45, TRIM * 0.8, TRIM * 0.45)
    blank()
    blank()  # 4. 공백 → 첫 그림이 오른쪽(홀수) 페이지에 오도록

    warn = []
    for f in files:
        img = clean_lineart(f)
        if min(img.size) < MIN_PX:
            warn.append(f"{os.path.basename(f)} {img.size[0]}x{img.size[1]}px")
        w, h = img.size
        s = min(ART / w, ART / h)
        dw, dh = w * s, h * s
        c.drawImage(ImageReader(img), (TRIM - dw) / 2, (TRIM - dh) / 2, dw, dh)
        blank()
        blank()  # 뒷면 공백 (마커 번짐 방지)

    # 색 테스트 페이지
    centered(c, "Color Test Page", TRIM - MARGIN - 30, 22, "Helvetica-Bold")
    c.setLineWidth(1.5)
    box, gap = 0.9 * inch, 0.25 * inch
    for r in range(5):
        for col in range(6):
            x = MARGIN + 0.3 * inch + col * (box + gap)
            y = MARGIN + 0.3 * inch + r * (box + gap)
            c.roundRect(x, y, box, box, 8)
    blank()
    blank()
    if pages % 2:
        blank()
    c.save()

    print(f"완료: {out}")
    print(f"그림 {len(files)}장 / 총 {pages}페이지 (KDP 페이지 수 입력값)")
    if warn:
        print("※ 해상도 부족(2250px 미만) — 인쇄 시 흐릴 수 있음:")
        for w_ in warn:
            print("   -", w_)


if __name__ == "__main__":
    main()
