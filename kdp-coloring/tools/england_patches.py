"""영국편 손질(finish_england.py 가 pages/NN.png 를 만든 뒤 실행): 
 12·26 코코 얼굴을 정식 카피바라 얼굴(24번)로 교체, 28 깃대 끝 동그라미 완성, 35 강아지 눈 다시 그리기."""
import numpy as np, os
from PIL import Image, ImageDraw
from scipy import ndimage as ndi


def _face(path, seed):
    im = Image.open(path).convert("RGB"); g = np.array(im.convert("L"))
    lab, _ = ndi.label(g > 140)
    return im, ndi.binary_fill_holes(lab == lab[seed[1], seed[0]])


def swap_face(pages, n, seed_t):
    src, ms = _face(os.path.join(pages, "24.png"), (700, 745))
    ys, xs = np.where(ms); sb = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    tgt, mt = _face(os.path.join(pages, f"{n:02d}.png"), seed_t)
    ys, xs = np.where(mt); tb = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    w, h = tb[2] - tb[0], tb[3] - tb[1]
    sc = src.crop(sb).resize((w, h), Image.LANCZOS)
    sm = Image.fromarray((ms[sb[1]:sb[3], sb[0]:sb[2]] * 255).astype("uint8")).resize((w, h), Image.LANCZOS)
    sm = ndi.binary_erosion(np.array(sm) > 128, iterations=4)
    t = np.array(tgt); reg = t[tb[1]:tb[3], tb[0]:tb[2]]
    mtc = mt[tb[1]:tb[3], tb[0]:tb[2]]
    reg[mtc] = 255
    k = sm & mtc
    reg[k] = np.array(sc)[k]
    Image.fromarray(t).save(os.path.join(pages, f"{n:02d}.png"))


def main(book="world/england"):
    pages = os.path.join(book, "pages")
    swap_face(pages, 12, (650, 1130))
    swap_face(pages, 26, (1000, 1040))
    p = os.path.join(pages, "28.png"); im = Image.open(p).convert("RGB"); d = ImageDraw.Draw(im)
    ox = 550
    d.rectangle([ox + 176, 40, ox + 260, 240], fill="white")
    d.ellipse([ox + 104, 44, ox + 188, 128], fill="white", outline="black", width=9)
    d.rectangle([ox + 127, 120, ox + 165, 135], fill="white")
    d.rectangle([ox + 120, 115, ox + 132, 140], fill="black"); d.rectangle([ox + 165, 115, ox + 176, 140], fill="black")
    im.save(p)
    p = os.path.join(pages, "35.png"); im = Image.open(p).convert("RGB"); d = ImageDraw.Draw(im)
    ox, oy = 850, 950
    d.rectangle([ox + 46, oy + 258, ox + 86, oy + 298], fill="white")
    d.ellipse([ox + 52, oy + 262, ox + 80, oy + 298], fill="black")
    d.ellipse([ox + 62, oy + 269, ox + 71, oy + 279], fill="white")
    im.save(p)


if __name__ == "__main__":
    import sys; main(*sys.argv[1:2])
