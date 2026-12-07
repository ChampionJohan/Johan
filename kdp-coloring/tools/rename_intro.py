#!/usr/bin/env python3
"""캐릭터 소개 그림(characters/intro.png)의 이름 글자 바꾸기: 원본 intro_orig.png 의 'PEPPY' → 'JJINNY'.
(Peppy 가 삼양 불닭 캐릭터 'Peppo'·'Hochi'와 비슷해 Jjinny(찐빵) 로 바꿈)
사용: python3 tools/rename_intro.py
"""
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "characters", "intro_orig.png")
OUT = os.path.join(ROOT, "characters", "intro.png")
FONT = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
BOX = (150, 1168, 360, 1232)          # 'PEPPY' 글자 자리
NAME = "JJINNY"

im = Image.open(SRC).convert("L")
d = ImageDraw.Draw(im)
d.rectangle(BOX, fill=255)
cx, cy = (BOX[0] + BOX[2]) / 2, (BOX[1] + BOX[3]) / 2 + 2
f = ImageFont.truetype(FONT, 46)
# 다른 이름처럼: 흰 글자 + 굵은 검은 테두리
d.text((cx, cy), NAME, font=f, fill=255, stroke_width=6, stroke_fill=0, anchor="mm")
im.save(OUT)
print("저장:", OUT)
