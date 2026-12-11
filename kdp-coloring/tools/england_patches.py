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


def _headmask(path, box, ymax=None, keep_all=False):
    im = Image.open(path).convert("RGB"); g = np.array(im.convert("L"))
    lab, n = ndi.label(g > 140)
    x0, y0, x1, y1 = box; m = np.zeros(g.shape, bool)
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        ys, xs = sl
        if xs.start >= x0 and xs.stop <= x1 and ys.start >= y0 and ys.stop <= y1:
            m |= lab == i
    m = ndi.binary_fill_holes(m)
    m = ndi.binary_dilation(m, iterations=9)
    m = ndi.binary_fill_holes(ndi.binary_closing(m, iterations=6))
    if ymax: m[ymax:] = False
    lab, n = ndi.label(m)
    if n > 1 and not keep_all:
        a = ndi.sum(m, lab, range(1, n + 1)); m = lab == (1 + int(np.argmax(a)))
    return im, m


def swap_head(pages, n, src_page=7, src_box=(190, 455, 740, 1000), src_ymax=968, tgt_box=(930, 790, 1470, 1170), scale=0.82, keep_x=1365):
    """코코 머리(모자·얼굴·포니테일) 통째로 정면 버전으로 교체"""
    src, ms = _headmask(os.path.join(pages, f"{src_page:02d}.png"), src_box, src_ymax, keep_all=True)
    tgt, mt = _headmask(os.path.join(pages, f"{n:02d}.png"), tgt_box)
    ys, xs = np.where(ms); sb = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    ys, xs = np.where(mt); tb = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    sc = src.crop(sb); sm = Image.fromarray((ms[sb[1]:sb[3], sb[0]:sb[2]] * 255).astype("uint8"))
    w, h = int(sc.width * scale), int(sc.height * scale)
    sc = sc.resize((w, h), Image.LANCZOS); sm = np.array(sm.resize((w, h), Image.LANCZOS)) > 128
    t = np.array(tgt); old = t.copy(); t[mt] = 255
    ox = (tb[0] + tb[2]) // 2 - w // 2 - 20; oy = tb[3] - h
    reg = t[oy:oy + h, ox:ox + w]; reg[sm] = np.array(sc)[sm]
    newm = np.zeros(mt.shape, bool); newm[oy:oy + h, ox:ox + w] = sm
    keep = ~newm; keep[:, :keep_x] = False        # 원래 포니테일(오른쪽 꼬리)은 그대로 살림
    t[keep & mt] = old[keep & mt]
    nm = ndi.binary_dilation(newm, iterations=4)
    for (x0, y0, x1, y1) in ((935, 930, 1005, 1100), (1230, 1148, 1345, 1173)):   # 옛 머리 흔적 지우기
        blk = t[y0:y1, x0:x1]; blk[~nm[y0:y1, x0:x1]] = 255
    dk = t[:, 922:934].mean(axis=(1, 2)) < 90     # 왼쪽 바닥선 위치(행) 찾아 머리 앞까지 이어 그림
    for y in range(930, 1100):
        if dk[y] and not dk[y - 1]:
            for yy in range(y, y + 6):
                row = t[yy, 934:1030]; row[~nm[yy, 934:1030]] = 0
    t[1160:1173, 1235:1345] = 255
    g = t.mean(2); sub = t[880:1120, 900:990]; gs = g[880:1120, 900:990]   # 머리 왼쪽의 옅은 잔선 정리
    near = ndi.binary_dilation(gs < 110, iterations=4)
    sub[(gs > 120) & ~near] = 255
    Image.fromarray(t).save(os.path.join(pages, f"{n:02d}.png"))


def main(book="world/england"):
    pages = os.path.join(book, "pages")
    swap_face(pages, 12, (650, 1130))
    swap_head(pages, 26)
    p = os.path.join(pages, "28.png"); im = Image.open(p).convert("RGB"); d = ImageDraw.Draw(im)
    ox = 550
    d.rectangle([ox + 176, 40, ox + 260, 240], fill="white")
    d.ellipse([ox + 104, 44, ox + 188, 128], fill="white", outline="black", width=9)
    d.rectangle([ox + 127, 120, ox + 165, 135], fill="white")
    d.rectangle([ox + 120, 115, ox + 132, 140], fill="black"); d.rectangle([ox + 165, 115, ox + 176, 140], fill="black")
    im.save(p)
    p = os.path.join(pages, "35.png"); im = Image.open(p).convert("RGB"); d = ImageDraw.Draw(im)
    ox, oy = 850, 950
    d.rectangle([ox + 46, oy + 260, ox + 90, oy + 302], fill="white")
    eye = im.crop((ox + 143, oy + 291, ox + 189, oy + 335))   # 오른쪽 눈을 그대로 복사해 두 눈을 같게
    im.paste(eye, (ox + 44, oy + 258))
    im.save(p)


if __name__ == "__main__":
    import sys; main(*sys.argv[1:2])
