#!/usr/bin/env python3
"""영국편 마무리: pages/hi_single → pages/NN.png (1600px, 같은 둥근 테두리, 28번 유니언 잭 합성)
사용: python3 -I tools/finish_england.py [world/england]"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from PIL import Image, ImageDraw
from finish_korea import frame
from draw_unionjack import draw_unionjack


def main(book="world/england"):
    pages = os.path.join(book, "pages")
    for n in range(1, 51):
        im = Image.open(os.path.join(pages, "hi_single", f"{n:02d}.png")).convert("RGB").resize((1600, 1600), Image.LANCZOS)
        if n == 28:   # 물결 깃발 → 평평한 유니언 잭 (깃대 x 674~726 은 그대로)
            ImageDraw.Draw(im).rectangle([730, 60, 1480, 640], fill="white")
            flag = draw_unionjack(720)
            im.paste(flag, (745, 240))
        frame(im).save(os.path.join(pages, f"{n:02d}.png"))
    print("done")


if __name__ == "__main__":
    main(*sys.argv[1:2])
