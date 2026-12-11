#!/usr/bin/env python3
"""영국편 마무리: pages/hi_single → pages/NN.png (1600px, 같은 둥근 테두리, 28번 유니언 잭 합성)
사용: python3 -I tools/finish_england.py [world/england]"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from PIL import Image, ImageDraw
from finish_korea import frame
import clean_ghost
from draw_unionjack import draw_unionjack


def main(book="world/england"):
    pages = os.path.join(book, "pages")
    for n in range(1, 51):
        im = Image.open(os.path.join(pages, "hi_single", f"{n:02d}.png")).convert("RGB").resize((1600, 1600), Image.LANCZOS)
        if n == 30:   # 원본에 색 테두리가 있어 안쪽 검은 테두리 안쪽만 잘라 다시 확대
            im = im.crop((84, 80, 1514, 1512)).resize((1600, 1600), Image.LANCZOS)
        if n == 28:   # 물결 깃발 → 평평한 유니언 잭 (깃대 x 674~726 은 그대로)
            ImageDraw.Draw(im).rectangle([730, 60, 1480, 640], fill="white")
            flag = draw_unionjack(720)
            im.paste(flag, (745, 240))
        if n == 30:   # 남은 색 조각(초록 모서리 등) 제거
            import numpy as np
            a = np.array(im); a[(a.max(2).astype(int) - a.min(2)) > 40] = 255; im = Image.fromarray(a)
        im, _ = clean_ghost.clean(im)   # 캐릭터 몸속에 비치는 배경 잔선 제거 (전 장)
        frame(im).save(os.path.join(pages, f"{n:02d}.png"))
    import england_patches; england_patches.main(book)
    print("done")


if __name__ == "__main__":
    main(*sys.argv[1:2])
