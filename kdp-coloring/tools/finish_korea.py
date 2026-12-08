#!/usr/bin/env python3
"""한국편 마무리: pages/hi(+hi_single 우선) → pages/NN.png
  1) 모든 장에 같은 둥근 테두리 다시 그리기(바깥 44px을 지우고 새로 그림)
  2) 47번 안내판의 비행기 그림 지우기
  3) 24번(벽 간판 자리), 28번(깃발 자리)에 공식 태극기 합성
사용: python3 -I tools/finish_korea.py [world/korea]
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from PIL import Image, ImageDraw
from draw_taegeukgi import draw_flag
import clean_ghost

BAND, INSET, RADIUS, LW = 46, 22, 40, 9


def frame(im):
    d = ImageDraw.Draw(im)
    w, h = im.size
    d.rectangle([0, 0, w, BAND], fill="white")
    d.rectangle([0, h - BAND, w, h], fill="white")
    d.rectangle([0, 0, BAND, h], fill="white")
    d.rectangle([w - BAND, 0, w, h], fill="white")
    d.rounded_rectangle([INSET, INSET, w - INSET, h - INSET], radius=RADIUS, outline="black", width=LW)
    return im


def paste_flag(im, box, lw_px=None):
    """box=(x0,y0,x1,y1) 안에 3:2 태극기를 가운데 맞춰 넣는다 (box 안을 먼저 하얗게)."""
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(im)
    d.rectangle(box, fill="white")
    bw, bh = x1 - x0, y1 - y0
    fw = min(bw, int(bh * 1.5))
    flag = draw_flag(fw, lw=lw_px or max(4, fw / 110)).convert("RGB")
    im.paste(flag, (x0 + (bw - flag.width) // 2, y0 + (bh - flag.height) // 2))


GHOST = {1, 2, 6, 9, 11, 12, 17, 20, 21, 24, 27, 30, 31, 33, 46}


def main(book="world/korea"):
    pages = os.path.join(book, "pages")
    outdir = pages
    for n in range(1, 51):
        name = f"{n:02d}.png"
        src = os.path.join(pages, "hi_single", name)
        if not os.path.exists(src):
            src = os.path.join(pages, "hi", name)
        im = Image.open(src).convert("RGB").resize((1600, 1600), Image.LANCZOS)
        if n == 47:    # 안내판 속 비행기 그림 지우기
            ImageDraw.Draw(im).rectangle([1325, 268, 1515, 382], fill="white")
        if n == 2:     # 안내판 속 비행기·가방 그림 지우기
            d=ImageDraw.Draw(im); d.rectangle([1115,85,1308,230],fill='white'); d.rectangle([1325,85,1490,230],fill='white')
        if n == 24:    # 벽 간판 → 태극기
            paste_flag(im, (430, 50, 1170, 420))
        if n == 28:    # 물결 깃발 자리 → 깃대에 붙은 평평한 태극기
            paste_flag(im, (652, 92, 1312, 588))
        if n == 1:     # 바나 코 모양 정리 + 코코 팔 선 진하게
            import numpy as _np
            a=_np.array(im); sub=a[560:820,760:960]; sub[sub<205]=40; im=Image.fromarray(a)
        if n == 1:     # 바나 입 다시 그리기(고리 모양 코 제거)
            d=ImageDraw.Draw(im); d.rectangle([584,1128,654,1190],fill='white'); d.rectangle([654,1139,668,1170],fill='white'); d.arc([590,1124,640,1170],20,160,fill='black',width=7)
        if n == 2:     # 코코 얼굴 윤곽 진하게
            import numpy as _np
            a=_np.array(im); sub=a[430:720,1100:1450]; sub[sub<205]=30; im=Image.fromarray(a)
        if n == 31:    # 카피 오른쪽 신발 코끝 선 이어주기
            ImageDraw.Draw(im).line([(380,1282),(378,1298)], fill='black', width=5)
        if n == 31:    # 라미 눈썹 완성
            d=ImageDraw.Draw(im); d.rectangle([730,760,796,792],fill='white'); d.line([(741,784),(783,797)], fill='black', width=10); [d.ellipse([x-5,y-5,x+5,y+5],fill='black') for x,y in ((741,784),(783,797))]
        if n == 31:    # 카피 들린 신발의 옅은 바깥선을 진하게(정리 전에)
            import numpy as _np
            a=_np.array(im); sub=a[1080:1260,60:300]; sub[sub<205]=30; im=Image.fromarray(a)
        if n == 31:    # 들린 신발: 바깥 밑창선 이어 그리고 몸통 속 바닥선 조각 지우기
            d=ImageDraw.Draw(im); d.rectangle([210,1128,254,1141],fill='white')
            d.line([(115,1213),(123,1227),(140,1234),(160,1236)], fill='black', width=6, joint='curve')
        if n in GHOST:  # 캐릭터 속에 비치는 배경 잔선 정리
            im, _ = clean_ghost.clean(im)
        frame(im).save(os.path.join(outdir, name))
    print("done", outdir)


if __name__ == "__main__":
    main(*(sys.argv[1:2]))
