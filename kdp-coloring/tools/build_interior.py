#!/usr/bin/env python3
"""KDP 컬러링북 속지 PDF 생성기.

<book>/pages/ 안의 이미지(01.png ~ 40.png, 파일명 순)를
8.5 x 8.5 인치, No bleed, 단면 인쇄(그림 뒷면 공백) PDF로 만듭니다.

구성: 제목 → 저작권 → "This book belongs to" → 공백 → (그림+공백)*N → 색 테스트 → 공백
사용: python3 tools/build_interior.py book1 --title "..." --author "..."
"""
import argparse
import glob
import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageOps
from reportlab.lib.units import inch
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# 어린이용 둥근 글씨체 Fredoka (SIL OFL, fonts/Fredoka-OFL.txt)
_FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts")
pdfmetrics.registerFont(TTFont("Kid", os.path.join(_FD, "Fredoka-500.ttf")))
pdfmetrics.registerFont(TTFont("Kid-Bold", os.path.join(_FD, "Fredoka-600.ttf")))

TRIM = 8.5 * inch          # 판형 8.5 x 8.5
MARGIN = 0.5 * inch        # KDP 최소 여백(0.375~0.5")보다 넉넉하게
ART = TRIM - 2 * MARGIN    # 그림 영역 7.5"
MIN_PX = 2250              # 7.5" x 300 DPI
EXTS = ("*.png", "*.jpg", "*.jpeg", "*.webp")
CAP_H = 0.85 * inch        # "Kapi Asks!" 문구 영역 높이


def load_captions(book):
    """scenes.md 에 질문·답 열이 있으면 {번호: (질문, 답)} 반환 (세계 시리즈용)."""
    path = os.path.join(book, "scenes.md")
    caps = {}
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 6 and re.fullmatch(r"\d\d", cells[0]):
                story = cells[6] if len(cells) >= 7 else ""
                caps[cells[0]] = (cells[4], cells[5], story)
                CAST[cells[0]] = cells[2]
    _pick_askers()
    return caps


CAST, ASKER = {}, {}
_EN = {"카피": "Kapi", "코코": "Coco", "김미": "Kimmy", "바나": "Bana", "찌니": "Jjinny", "라미": "Rami", "패니": "Panny", "배추": "Bechu"}


def _pick_askers():
    """질문하는 친구를 쪽마다 돌아가며 정한다: 그 장면에 나오는 친구(카피 포함) 중 지금까지 덜 물어본 친구.
    → 7명이 골고루 묻는다."""
    used = {v: 0 for v in _EN.values()}
    for no in sorted(CAST):
        names = []
        for n in [x.strip() for x in CAST[no].split(",")]:
            names += list(_EN) if n == "전원" else [n]
        cand = [_EN[n] for n in dict.fromkeys(names) if n in _EN] or ["Kapi"]
        who = min(cand, key=lambda w: used[w])
        used[who] += 1
        ASKER[no] = who


def fit(text, font, size, width):
    while size > 8 and stringWidth(text, font, size) > width:
        size -= 0.5
    return size


def draw_caption(c, q, a):
    """그림 아래에 'Kapi Asks: 질문 / 답' 2줄과 색칠용 둥근 테두리."""
    c.setLineWidth(1.5)
    c.roundRect(MARGIN, MARGIN, ART, CAP_H - 0.1 * inch, 10)
    w = ART - 0.4 * inch
    l1 = f"Kapi Asks: {q}"
    s1 = fit(l1, "Kid-Bold", 13, w)
    c.setFont("Kid-Bold", s1)
    c.drawCentredString(TRIM / 2, MARGIN + CAP_H * 0.55, l1)
    s2 = fit(a, "Kid", 12, w)
    c.setFont("Kid", s2)
    c.drawCentredString(TRIM / 2, MARGIN + CAP_H * 0.2, a)


def wrap(text, font, size, width):
    # 숫자와 단위는 한 덩어리로(4 km, 800 m, 14 hours 가 줄바꿈으로 갈라지지 않게)
    words, lines, cur = re.findall(r"[\d][\d.,]* \S+|\S+", text), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if stringWidth(t, font, size) <= width:
            cur = t
        else:
            lines.append(cur); cur = w
    return lines + [cur] if cur else lines


def draw_story_page(c, no, story, q, a):
    """동화책 모드: 왼쪽 페이지에 이야기 + Kapi Asks, 오른쪽 페이지에 색칠 그림."""
    w = ART - 0.6 * inch
    size = 22
    lines = wrap(story, "Kid-Bold", size, w)
    while len(lines) > 4 and size > 14:
        size -= 1
        lines = wrap(story, "Kid-Bold", size, w)
    lead = size * 1.45
    y = TRIM * 0.62 + (len(lines) - 1) * lead / 2
    c.setFont("Kid-Bold", size)
    for ln in lines:
        c.drawCentredString(TRIM / 2, y, ln); y -= lead
    # Kapi Asks 상자
    bh = 1.5 * inch
    c.setLineWidth(1.5)
    c.roundRect(MARGIN + 0.3 * inch, MARGIN + 0.5 * inch, ART - 0.6 * inch, bh, 14)
    c.setFont("Kid-Bold", 15)
    c.drawCentredString(TRIM / 2, MARGIN + 0.5 * inch + bh - 0.38 * inch, "Kapi Asks!")
    for i, (txt, font) in enumerate([(q, "Kid"), (a, "Kid")]):
        sz = 13
        ls = wrap(txt, font, sz, w - 0.4 * inch)
        c.setFont(font, sz)
        yy = MARGIN + 0.5 * inch + bh - 0.72 * inch - i * 0.42 * inch
        for ln in ls[:2]:
            c.drawCentredString(TRIM / 2, yy, ln); yy -= sz * 1.2
    c.setFont("Kid", 10)
    c.drawCentredString(TRIM / 2, MARGIN * 0.6, str(int(no)))


FACE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "characters", "faces")  # tools/make_faces.py


def _star(c, cx, cy, r, lw=1.4):
    """색칠할 수 있는 빈 별."""
    pts = []
    for k in range(10):
        ang = math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    path = c.beginPath()
    path.moveTo(*pts[0])
    for pt in pts[1:]:
        path.lineTo(*pt)
    path.close()
    c.setLineWidth(lw); c.setDash()
    c.drawPath(path, stroke=1, fill=0)


def _globe(c, cx, cy, r, lw=1.4):
    """색칠용 지구본: 동그라미 + 경선·위선 + 받침대."""
    c.setLineWidth(lw); c.setDash()
    c.circle(cx, cy, r, stroke=1, fill=0)
    for k in (0.5,):                                        # 경선(세로 타원)
        c.ellipse(cx - r * k, cy - r, cx + r * k, cy + r, stroke=1, fill=0)
    c.line(cx, cy - r, cx, cy + r)
    for t in (-0.5, 0.0, 0.5):                              # 위선(가로줄)
        hw = r * (1 - t * t) ** 0.5
        c.line(cx - hw, cy + r * t, cx + hw, cy + r * t)
    c.arc(cx - r * 1.22, cy - r * 1.22, cx + r * 1.22, cy + r * 1.22, 200, 140)   # 받침 고리
    c.line(cx, cy - r * 1.22, cx, cy - r * 1.45)
    c.line(cx - r * 0.5, cy - r * 1.45, cx + r * 0.5, cy - r * 1.45)


def draw_header(c, text, x0, w):
    """왼쪽 글 쪽 맨 위: 지구본 + 책 제목(예: Kapi's World Trip: USA)."""
    r = 0.22 * inch
    cy = TRIM - MARGIN - 0.1 * inch
    _globe(c, x0 + r * 1.25, cy, r)
    c.setFont("Kid-Bold", 20)
    c.drawString(x0 + 2.5 * r + 0.15 * inch, cy - 7, text)


def draw_facing_text(c, no, story, q, asker="Kapi", header=""):
    """마주 보는 왼쪽 쪽(유아용): 점선 말풍선 이야기 + 말하는 친구 + 질문 카드(이름표·별·답 한 줄). 오른쪽은 글 없는 그림."""
    x0, w = MARGIN + 0.15 * inch, ART - 0.3 * inch
    pad = 0.3 * inch
    c.setStrokeColorRGB(0, 0, 0); c.setFillColorRGB(0, 0, 0)
    if header:
        draw_header(c, header, x0, w)

    # ── 아래: 질문 카드 ──
    qs = 17
    qlines = wrap(q, "Kid-Bold", qs, w - 2 * pad)
    qh = 0.55 * inch + len(qlines) * qs * 1.35 + 0.75 * inch + 0.35 * inch
    qy = MARGIN + 0.1 * inch
    c.setLineWidth(2.2); c.setDash()
    c.roundRect(x0, qy, w, qh, 18)
    # 이름표(알약 모양)가 카드 윗선에 걸쳐 있음
    tag = f"{asker} Asks #{no}"
    tw = stringWidth(tag, "Kid-Bold", 17) + 0.9 * inch
    tx, ty, th = x0 + 0.35 * inch, qy + qh - 0.22 * inch, 0.44 * inch
    c.setFillColorRGB(1, 1, 1)
    c.roundRect(tx, ty, tw, th, th / 2, stroke=1, fill=1)
    c.setFillColorRGB(0, 0, 0)
    c.setFont("Kid-Bold", 17)
    c.drawString(tx + 0.45 * inch, ty + 0.13 * inch, tag)
    _star(c, tx + 0.24 * inch, ty + th / 2, 0.13 * inch)
    _star(c, tx + tw - 0.24 * inch, ty + th / 2, 0.13 * inch)
    # 오른쪽 위 물음표 동그라미
    c.setLineWidth(2.2)
    c.circle(x0 + w - 0.45 * inch, qy + qh, 0.28 * inch, stroke=1, fill=0)
    c.setFillColorRGB(1, 1, 1)
    c.circle(x0 + w - 0.45 * inch, qy + qh, 0.27 * inch, stroke=0, fill=1)
    c.setFillColorRGB(0, 0, 0)
    c.circle(x0 + w - 0.45 * inch, qy + qh, 0.28 * inch, stroke=1, fill=0)
    c.setFont("Kid-Bold", 24)
    c.drawCentredString(x0 + w - 0.45 * inch, qy + qh - 0.11 * inch, "?")
    y = qy + qh - 0.55 * inch
    c.setFont("Kid-Bold", qs)
    for ln in qlines:
        y -= qs
        c.drawString(x0 + pad, y, ln)
        y -= qs * 0.35
    y -= 0.45 * inch
    c.setFont("Kid-Bold", 17)
    c.drawString(x0 + pad, y, "My answer:")
    lx = x0 + pad + stringWidth("My answer:", "Kid-Bold", 17) + 8
    c.setLineWidth(2.4); c.setDash(0.1, 6); c.setLineCap(1)
    c.line(lx, y - 3, x0 + w - pad, y - 3)                 # 답 쓰는 한 줄(동글동글 점선)
    c.setDash(); c.setLineCap(0)
    c.setFont("Kid", 10)
    c.drawString(x0 + pad, qy + 0.14 * inch, "(Check your answer on the last page!)")
    q_top = qy + qh + th / 2

    # ── 가운데: 말하는 친구 ──
    ch_h = 1.6 * inch                      # 잘리지 않게 여백 둔 그림을 조금 작게
    ch_bottom = q_top + 0.3 * inch
    ch_x = x0 + 0.15 * inch
    face = os.path.join(FACE_DIR, asker + ".png")
    ch_w = 0
    if os.path.exists(face):
        im = Image.open(face).convert("L")
        ch_w = ch_h * im.size[0] / im.size[1]
        c.drawImage(ImageReader(im), ch_x, ch_bottom, ch_w, ch_h)

    # ── 위: 점선 말풍선(이야기) — 위 여백을 두고 조금 아래로 ──
    ss = 17
    slines = wrap(story, "Kid-Bold", ss, w - 2 * pad)
    while len(slines) > 5 and ss > 13:
        ss -= 1
        slines = wrap(story, "Kid-Bold", ss, w - 2 * pad)
    sh = len(slines) * ss * 1.45 + 2 * pad - ss * 0.45
    sy = ch_bottom + ch_h + 0.45 * inch
    sy = min(sy, TRIM - MARGIN - 0.62 * inch - sh)
    c.setLineWidth(2.2); c.setDash(7, 5)
    c.roundRect(x0, sy, w, sh, 26)
    # 꼬리: 친구 머리 쪽으로
    bx = ch_x + max(ch_w, 1.2 * inch) * 0.55
    base = [(bx, sy), (bx + 0.5 * inch, sy)]
    tip = (bx + 0.05 * inch, sy - 0.42 * inch)
    c.setDash(); c.setFillColorRGB(1, 1, 1); c.setStrokeColorRGB(1, 1, 1)
    p = c.beginPath(); p.moveTo(base[0][0] + 2, sy + 2); p.lineTo(base[1][0] - 2, sy + 2); p.lineTo(*tip); p.close()
    c.drawPath(p, stroke=0, fill=1)
    c.setStrokeColorRGB(0, 0, 0); c.setFillColorRGB(0, 0, 0)
    c.setDash(7, 5); c.setLineWidth(2.2)
    c.line(base[0][0], sy, tip[0], tip[1]); c.line(base[1][0], sy, tip[0], tip[1])
    c.setDash()
    y = sy + sh - pad
    c.setFont("Kid-Bold", ss)
    for ln in slines:
        y -= ss
        c.drawString(x0 + pad, y, ln)
        y -= ss * 0.45
    # 빈 자리에 색칠할 작은 별들
    for fx, fy, r in ((0.58, 0.6, 0.26), (0.77, 0.8, 0.18), (0.9, 0.45, 0.28), (0.72, 0.22, 0.16)):
        _star(c, x0 + w * fx, ch_bottom + ch_h * fy, r * inch)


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


def _ink(gray, x, y, w, h):
    """그림(회색조, ART 크기에 대응) 안 영역 (pt 좌표, 아래 기준)의 검은 선 비율."""
    W, H = gray.size
    k = W / ART
    box = (int(x * k), int((ART - y - h) * k), int((x + w) * k), int((ART - y) * k))
    reg = gray.crop(box)
    hist = reg.histogram()
    return sum(hist[:128]) / max(1, reg.size[0] * reg.size[1])


def _label_lines(text, font, size, width):
    return wrap(text, font, size, width - 0.3 * inch)


def draw_combined(c, img, story, q, a, dotted=False, no=None, asker="Kapi"):
    """한 페이지 모드: 그림은 전체 크기(7.5"), 이야기·Kapi Asks 는 그림 안 빈 곳에 흰 글상자로 얹음."""
    iw, ih = img.size
    sc = min(ART / iw, ART / ih)
    dw, dh = iw * sc, ih * sc
    ox, oy = (TRIM - dw) / 2, (TRIM - dh) / 2
    c.drawImage(ImageReader(img), ox, oy, dw, dh)
    gray = img.convert("L").resize((300, 300))
    inset = 0.28 * inch

    def layout(text_parts, width):
        """[(text, font, size)] → 줄 목록과 상자 높이."""
        lines = []
        for t, f, sz in text_parts:
            for ln in _label_lines(t, f, sz, width):
                lines.append((ln, f, sz))
        h = sum(sz * 1.25 for _, _, sz in lines) + 0.30 * inch
        return lines, h

    boxes = [
        [(story, "Kid-Bold", 14)],
        [((f"{asker} Asks #{no}: " if no else f"{asker} Asks: ") + q, "Kid-Bold", 14.5), ("My answer: " + "_" * 30, "Kid-Bold", 16), ("(Check your answer on the last page!)", "Kid", 10)],
    ]
    for bi, parts in enumerate(boxes):
        # 모든 쪽 통일: 이야기는 항상 위, Kapi Asks/Says 는 항상 아래, 둘 다 가운데·같은 너비
        width = dw * 0.86
        lines, h = layout(parts, width)
        xx = (dw - width) / 2
        yy = dh - inset - h if bi == 0 else inset
        c.setFillColorRGB(1, 1, 1)
        c.setStrokeColorRGB(0, 0, 0)
        c.setLineWidth(1.2)
        if dotted:
            # 그림은 그대로 두고, 상자 테두리만 흐린 점선 → 밑 그림 선이 잘 보임
            c.saveState()
            # 반투명 흰 바탕: 밑 그림 선은 연하게 보이고 글씨가 또렷해짐
            c.setFillColorRGB(1, 1, 1); c.setFillAlpha(0.6)
            c.roundRect(ox + xx, oy + yy, width, h, 9, stroke=0, fill=1)
            c.setFillAlpha(1)
            # 오른쪽 아래 옅은 그림자 → 상자에 살짝 명암
            c.setStrokeColorRGB(0.75, 0.75, 0.75); c.setLineWidth(2.2)
            c.roundRect(ox + xx + 1.6, oy + yy - 1.6, width, h, 9, stroke=1, fill=0)
            c.setStrokeColorRGB(0.45, 0.45, 0.45); c.setLineWidth(1.0); c.setDash(3, 3)
            c.roundRect(ox + xx, oy + yy, width, h, 9, stroke=1, fill=0)
            c.restoreState()
        else:
            c.roundRect(ox + xx, oy + yy, width, h, 9, stroke=1, fill=1)
        ty = oy + yy + h - 0.15 * inch
        for ln, f, sz in lines:
            ty -= sz
            x0 = ox + xx + 0.15 * inch          # 왼쪽 정렬(글줄 시작을 맞춤)
            if dotted:  # 글자 둘레에만 얇은 흰 테두리 → 그림 선 위에서도 읽힘
                c.saveState()
                t = c.beginText(x0, ty); t.setFont(f, sz); t.setTextRenderMode(1)
                c.setStrokeColorRGB(1, 1, 1); c.setLineWidth(2.2); t.textLine(ln); c.drawText(t)
                c.restoreState()
            c.setFillColorRGB(0, 0, 0)
            c.setFont(f, sz)
            c.drawString(x0, ty, ln)
            ty -= sz * 0.25


def centered(c, text, y, size, font="Kid"):
    c.setFont(font, size)
    c.drawCentredString(TRIM / 2, y, text)


CHARS = [  # (파일명, 이름, 한 줄 소개) — 모든 책 공통 캐릭터 소개 페이지
    ("kapi", "Kapi", "Curious capybara from the USA"),
    ("coco", "Coco", "Kapi's twin sister, loves maps"),
    ("kimmy", "Kimmy", "Shy but brave rice ball"),
    ("bana", "Bana", "Kind banana-milk big sister"),
    ("jjinny", "Jjinny", "Sporty chick, tries everything"),
    ("rami", "Rami", "Funny noodle boy"),
    ("panny", "Panny", "Pancake cheerleader"),
]
CHAR_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "characters")


def book_char(book, name):
    """책별 전용 그림(<book>/characters/<name>)이 있으면 그것, 없으면 characters/<name>."""
    p = os.path.join(book, "characters", name) if book else ""
    return p if p and os.path.exists(p) else os.path.join(CHAR_DIR, name)


def intro_page(c, book=None):
    """'Meet the Friends!' 캐릭터 소개 (윗줄 4명, 아랫줄 3명). characters/ 에 그림이 없으면 False."""
    sheet = book_char(book, "intro.png")  # 이름까지 그려진 한 장짜리 소개 그림이 있으면 우선 사용
    if os.path.exists(sheet):
        img = clean_lineart(sheet)
        c.drawImage(ImageReader(img), MARGIN, MARGIN, ART, ART)
        return True
    paths = [os.path.join(CHAR_DIR, f + ".png") for f, _, _ in CHARS]
    if not all(os.path.exists(p) for p in paths):
        return False
    centered(c, "Meet the Friends!", TRIM - MARGIN - 0.35 * inch, 30, "Kid-Bold")
    cell = ART / 4
    img_s = cell - 0.15 * inch
    rows = [(CHARS[:4], paths[:4]), (CHARS[4:], paths[4:])]
    top = TRIM - MARGIN - 0.75 * inch
    for r, (chars, ps) in enumerate(rows):
        x0 = MARGIN + (ART - cell * len(chars)) / 2
        y_img = top - img_s - r * (img_s + 0.95 * inch)
        for k, ((_, name, line), pth) in enumerate(zip(chars, ps)):
            cx = x0 + cell * k + cell / 2
            img = clean_lineart(pth)
            c.drawImage(ImageReader(img), cx - img_s / 2, y_img, img_s, img_s)
            c.setFont("Kid-Bold", 17)
            c.drawCentredString(cx, y_img - 0.3 * inch, name)
            c.setFont("Kid", fit(line, "Kid", 10, cell - 0.08 * inch))
            c.drawCentredString(cx, y_img - 0.55 * inch, line)
    return True


def guest_page(c, book):
    """특별 게스트 소개 쪽: <book>/guest.txt (1행 이름, 2행 한 줄 소개, 나머지 줄 설명) + 그림 characters/faces/<이름>.png"""
    gp = os.path.join(book, "guest.txt")
    if not os.path.exists(gp):
        return False
    lines = [l.strip() for l in open(gp, encoding="utf-8") if l.strip()]
    name, tag, rest = lines[0], lines[1], lines[2:]
    pic = os.path.join(CHAR_DIR, "faces", name + ".png")
    centered(c, "Special Guest!", TRIM - MARGIN - 0.45 * inch, 30, "Kid-Bold")
    centered(c, name, TRIM - MARGIN - 0.95 * inch, 24, "Kid-Bold")
    centered(c, tag, TRIM - MARGIN - 1.3 * inch, 13)
    img = clean_lineart(pic)
    iw, ih = img.size
    box = ART - 0.2 * inch
    sc = min(box / iw, (TRIM - 2 * MARGIN - 3.4 * inch) / ih)
    c.drawImage(ImageReader(img), (TRIM - iw * sc) / 2, MARGIN + 1.2 * inch, iw * sc, ih * sc)
    y = MARGIN + 0.85 * inch
    for l in rest:
        centered(c, l, y, 12)
        y -= 0.24 * inch
    return True


def yut_page(c, book):
    """윷놀이 설명 쪽: <book>/yut.txt 가 있을 때만 (나라별 보너스 쪽)."""
    if not os.path.exists(os.path.join(book, "yut.txt")):
        return False
    centered(c, "How to Play Yutnori", TRIM - MARGIN - 0.45 * inch, 28, "Kid-Bold")
    centered(c, "Toss the four wooden sticks! How they land tells you how many spaces to move.", TRIM - MARGIN - 0.85 * inch, 11)
    rows = [("Do", "1 space", 1, "One stick lands flat-side up!"),
            ("Gae", "2 spaces", 2, "Two sticks land flat-side up!"),
            ("Geol", "3 spaces", 3, "Three sticks land flat-side up!"),
            ("Yut", "4 spaces + toss again!", 4, "All four sticks land flat-side up!"),
            ("Mo", "5 spaces + toss again!", 0, "All four sticks land round-side up!")]
    y = TRIM - MARGIN - 1.7 * inch
    x0 = MARGIN + 0.1 * inch
    for name, move, flat, desc in rows:
        c.setFont("Kid-Bold", 20)
        c.drawString(x0, y + 0.2 * inch, name)
        c.setFont("Kid", 12)
        c.drawString(x0, y - 0.02 * inch, move)
        for k in range(4):
            cx = x0 + 2.3 * inch + k * 0.62 * inch
            c.setLineWidth(2.5)
            if k < flat:
                c.setFillColorRGB(1, 1, 1)
            else:
                c.setFillColorRGB(0.15, 0.15, 0.15)
            c.roundRect(cx, y - 0.1 * inch, 0.34 * inch, 0.62 * inch, 0.12 * inch, fill=1, stroke=1)
        c.setFillColorRGB(0, 0, 0)
        c.setFont("Kid", 12)
        c.drawString(x0 + 5.0 * inch, y + 0.12 * inch, desc)
        y -= 1.05 * inch
    c.setFont("Kid", 11)
    centered(c, "White stick = flat side up.  Dark stick = round side up.", MARGIN + 0.35 * inch, 11)
    return True


def answer_key(c, items, blank):
    """책 뒤 정답 쪽: 아이가 'My answer' 칸에 쓴 답을 맞춰 보는 곳 (2단)."""
    top = TRIM - MARGIN - 0.75 * inch
    col_w = (TRIM - 2 * MARGIN - 0.3 * inch) / 2
    size, lh = 9.5, 12.5

    def header():
        centered(c, "Answers", TRIM - MARGIN - 0.2 * inch, 22, "Kid-Bold")
        centered(c, "Did you get them right? Check your answers here!", TRIM - MARGIN - 0.48 * inch, 11)

    header()
    col, y = 0, top
    for no, ans in items:
        lines = wrap(f"{no}. {ans}", "Kid", size, col_w)
        if y - lh * len(lines) < MARGIN:
            if col == 0:
                col, y = 1, top
            else:
                blank(); header(); col, y = 0, top
        x = MARGIN + col * (col_w + 0.3 * inch)
        for k, ln in enumerate(lines):
            c.setFont("Kid", size)
            c.drawString(x + (0 if k == 0 else 10), y, ln)
            y -= lh
        y -= 3
    blank()


def _sheet_crop(box):
    """캐릭터 소개 그림(characters/intro.png)에서 이름 글자 없이 캐릭터 줄만 잘라 쓴다 (1264px 기준 좌표)."""
    from PIL import Image
    im = Image.open(os.path.join(CHAR_DIR, "intro.png")).convert("L")
    s = im.size[0] / 1264
    return im.crop(tuple(int(v * s) for v in box)).point(lambda v: 255 if v > 200 else v)  # 회색 바탕 제거


def _heart_halfw(yu):
    """하트 곡선(x=16sin^3t, y 아래로 +)에서 높이 yu(단위)일 때 바깥 반폭(단위)."""
    best = 0.0
    for k in range(2000):
        t = math.pi * k / 2000
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        if abs(y - yu) < 0.25:
            best = max(best, x)
    return best


def belongs_page(c, book=None):
    heart = book_char(book, "belongs_heart.png")  # 친구 7명 + 가운데 꽃 하트 (tools/make_belongs_heart.py)
    if os.path.exists(heart):
        import json
        meta = json.load(open(book_char(book, "belongs_heart.json")))
        side = ART
        x0, y0 = MARGIN, MARGIN
        c.drawImage(ImageReader(clean_lineart(heart)), x0, y0, side, side)
        rows = meta["inner_rows"]                   # 하트 안쪽 영역: [위에서부터 y, 왼쪽 x, 오른쪽 x] (그림 크기 대비)
        top, bot = rows[0][0], rows[-1][0]
        pad = 0.10 * inch

        def span(f):                                 # 안쪽 높이의 f 지점: (PDF y, 왼쪽 x, 오른쪽 x)
            yf = top + f * (bot - top)
            r = min(rows, key=lambda r: abs(r[0] - yf))
            return y0 + side - yf * side, x0 + r[1] * side + pad, x0 + r[2] * side - pad

        c.setFillColorRGB(0, 0, 0)
        t = "This Book Belongs To"
        y, l, r = span(0.25)
        fs = 20
        while c.stringWidth(t, "Kid-Bold", fs) > (r - l) and fs > 10:
            fs -= 0.5
        c.setFont("Kid-Bold", fs)
        c.drawCentredString((l + r) / 2, y - fs * 0.35, t)
        c.setLineWidth(1.4)
        for f in (0.47, 0.66):                       # 이름 2줄(긴 이름도 두 줄로)
            y, l, r = span(f)
            c.line(l + 0.05 * inch, y, r - 0.05 * inch, y)
        return
    centered(c, "This Book Belongs To", TRIM - MARGIN - 0.55 * inch, 30, "Kid-Bold")
    c.setLineWidth(1.5)
    for k in range(2):
        y = TRIM - MARGIN - 1.25 * inch - k * 0.6 * inch
        c.line(MARGIN + 0.2 * inch, y, TRIM - MARGIN - 0.2 * inch, y)
    if os.path.exists(os.path.join(CHAR_DIR, "intro.png")):
        img = _sheet_crop((36, 185, 1232, 660))  # 카피·코코·김미·바나
        w, h = img.size
        dw = ART - 0.2 * inch
        dh = dw * h / w
        c.drawImage(ImageReader(img), (TRIM - dw) / 2, MARGIN + 0.5 * inch, dw, dh)


BELONGS_DY = -0.006   # 가운데 빈 원의 중심 위치 보정(그림 크기 대비, +는 위로)
BELONGS_R = 0.11   # 빈 원 반지름(그림 크기 대비)


def color_test(c):
    centered(c, "Color Test Page", TRIM - MARGIN - 0.35 * inch, 26, "Kid-Bold")
    centered(c, "Try your crayons, pencils and markers here first!", TRIM - MARGIN - 0.65 * inch, 12)
    art = os.path.join(CHAR_DIR, "color_test.png")  # 찌니 물건 모음 (라면·우유·컵·치약·수건·장갑·양말·안경 등)
    if os.path.exists(art):
        img = clean_lineart(art)
        w, h = img.size
        dh = TRIM - 2 * MARGIN - 0.95 * inch
        dw = dh * w / h
        c.drawImage(ImageReader(img), (TRIM - dw) / 2, MARGIN, dw, dh)
        return
    c.setLineWidth(1.5)
    box, gap = 0.75 * inch, 0.2 * inch
    cols = 7
    x0 = (TRIM - cols * box - (cols - 1) * gap) / 2
    for r in range(3):
        for col in range(cols):
            c.roundRect(x0 + col * (box + gap), TRIM - MARGIN - 1.75 * inch - r * (box + gap), box, box, 8)
    if os.path.exists(os.path.join(CHAR_DIR, "intro.png")):
        img = _sheet_crop((110, 760, 1130, 1160))  # 찌니·라미·패니
        w, h = img.size
        dh = 3.1 * inch
        dw = dh * w / h
        c.drawImage(ImageReader(img), (TRIM - dw) / 2, MARGIN + 0.1 * inch, dw, dh)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("book", help="책 폴더 (예: book1)")
    ap.add_argument("--title", default="Kapi's Korea Trip")
    ap.add_argument("--subtitle", default="Welcome to Korea!")
    ap.add_argument("--author", default="Jaehyuk Choi")
    ap.add_argument("--year", default="2026")
    ap.add_argument("--out", default=None)
    ap.add_argument("--next", default="Korea", help="마지막 쪽 'See you in ...!' 다음 나라")
    ap.add_argument("--solid", dest="dotted", action="store_false", help="글상자를 흰색으로 채움 (기본: 밑 그림을 점선으로 남김)")
    ap.add_argument("--combined", action="store_true", help="이야기+그림 한 페이지, 양면 인쇄(종이 절약)")
    ap.add_argument("--single", action="store_true", help="그림 뒷면을 비움(한 면 인쇄). 색 테스트는 소유자 쪽 다음")
    ap.add_argument("--facing", action="store_true", help="--combined --single 과 함께: 왼쪽 쪽에 이야기·질문·답 줄, 오른쪽에 글 없는 그림")
    a = ap.parse_args()

    files = sorted(f for e in EXTS for f in glob.glob(os.path.join(a.book, "pages", e))
                   if os.path.splitext(os.path.basename(f))[0] != "map")  # 지도는 앞부분에 따로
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
    centered(c, a.title, TRIM * 0.62, 30, "Kid-Bold")
    centered(c, a.subtitle, TRIM * 0.54, 20)
    centered(c, a.author, TRIM * 0.25, 14)
    blank()
    # 2. 저작권
    c.setFont("Kid", 9)
    for i, line in enumerate([
        f"Copyright (c) {a.year} {a.author}. All rights reserved.",
        "No part of this book may be reproduced in any form without written",
        "permission from the author, except for personal use of the coloring pages.",
        "All characters are original. No affiliation with any food brand.",
    ]):
        c.drawString(MARGIN, MARGIN + 60 - i * 13, line)
    blank()
    # 3. 소유자 페이지 (친구들 그림)
    belongs_page(c, a.book)
    blank()
    if a.single:
        blank()
        color_test(c)  # 색 테스트를 앞쪽에: 책을 받자마자 색을 시험해 볼 수 있게
        blank(); blank()
    if intro_page(c, a.book):  # 모든 책 공통: 캐릭터 소개
        blank()
        if a.single:
            blank()
    if guest_page(c, a.book):  # 나라별 특별 게스트 소개 (guest.txt 가 있을 때)
        blank()
        if a.single:
            blank()
    if yut_page(c, a.book):  # 윷놀이 방법 보너스 쪽 (yut.txt 있을 때)
        blank()
        if a.single:
            blank()
    map_png = os.path.join(a.book, "pages", "map.png")
    if os.path.exists(map_png):  # 나라 지도 + 국기 (tools/make_map.py)
        c.drawImage(ImageReader(clean_lineart(map_png)), MARGIN, MARGIN, ART, ART)
        blank()
        if a.single and not a.facing:
            blank()
    caps = load_captions(a.book)
    names = [os.path.splitext(os.path.basename(f))[0] for f in files]
    storybook = all(caps.get(n, ("", "", ""))[2] for n in names)

    if a.combined and a.facing:
        for i, (n, f) in enumerate(zip(names, files)):
            q, ans, st = caps.get(n, ("", "", ""))
            draw_facing_text(c, i + 1, st, q, ASKER.get(n, "Kapi"),
                             f"{a.title}: {a.subtitle}" if a.subtitle else a.title)      # 왼쪽(짝수) 쪽
            blank()
            img = clean_lineart(f)
            iw, ih = img.size
            sc = min(ART / iw, ART / ih)
            c.drawImage(ImageReader(img), (TRIM - iw * sc) / 2, (TRIM - ih * sc) / 2, iw * sc, ih * sc)   # 오른쪽(홀수) 쪽
            blank()
        centered(c, "The End", TRIM * 0.55, 30, "Kid-Bold")
        centered(c, f"See you in {a.next}!", TRIM * 0.45, 18)
        blank()
        answer_key(c, [(i + 1, caps.get(n, ("", "", ""))[1]) for i, n in enumerate(names)], blank)
        if pages % 2:
            blank()
        c.save()
        print(f"완료: {out}")
        print(f"그림 {len(files)}장 / 총 {pages}페이지 (왼쪽 글·오른쪽 그림)")
        return

    if a.combined:
        for i, (n, f) in enumerate(zip(names, files)):
            q, ans, st = caps.get(n, ("", "", ""))
            draw_combined(c, clean_lineart(f), st, q, ans, a.dotted, no=i + 1, asker=ASKER.get(names[i], "Kapi"))   # 질문 번호 = 정답 쪽 번호
            blank()
            if a.single:
                blank()  # 한 면 인쇄: 그림 뒷면은 비움 (사인펜 번짐 방지)
        centered(c, "The End", TRIM * 0.55, 30, "Kid-Bold")
        centered(c, f"See you in {a.next}!", TRIM * 0.45, 18)
        blank()
        if not a.single:
            color_test(c)
            blank()
        answer_key(c, [(i + 1, caps.get(n, ("", "", ""))[1]) for i, n in enumerate(names)], blank)  # 맨 마지막 장
        if pages % 2:
            blank()
        c.save()
        print(f"완료: {out}")
        print(f"그림 {len(files)}장 / 총 {pages}페이지 (KDP 페이지 수 입력값, {'한 면 그림' if a.single else '양면 그림'})")
        return

    def story_or_blank(n):
        if storybook:
            q, ans, st = caps[n]
            draw_story_page(c, n, st, q, ans)
        blank()

    # 4. (동화책 모드) 첫 이야기 / (일반) 공백 → 첫 그림이 오른쪽(홀수) 페이지
    story_or_blank(names[0])

    warn = []
    for i, f in enumerate(files):
        img = clean_lineart(f)
        if min(img.size) < MIN_PX:
            warn.append(f"{os.path.basename(f)} {img.size[0]}x{img.size[1]}px")
        w, h = img.size
        cap = None if storybook else caps.get(names[i])
        box = ART - CAP_H if cap else ART
        s = min(box / w, box / h)
        dw, dh = w * s, h * s
        if cap:
            c.drawImage(ImageReader(img), (TRIM - dw) / 2, TRIM - MARGIN - dh, dw, dh)
            draw_caption(c, cap[0], cap[1])
        else:
            c.drawImage(ImageReader(img), (TRIM - dw) / 2, (TRIM - dh) / 2, dw, dh)
        blank()
        if i + 1 < len(files):
            story_or_blank(names[i + 1])  # 다음 그림의 이야기(왼쪽) 또는 공백
        else:
            if storybook:
                centered(c, "The End", TRIM / 2, 30, "Kid-Bold")
            blank()

    color_test(c)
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
