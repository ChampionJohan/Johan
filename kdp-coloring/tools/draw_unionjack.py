#!/usr/bin/env python3
"""색칠용 유니언 잭(윤곽선만, 안은 흰색). 영역 라벨 이미지에서 경계선을 뽑아 그린다."""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi


def draw_unionjack(w, lw=None):
    h = w // 2
    S = 4                                     # 4배 크게 그린 뒤 줄이기
    W, H = w * S, h * S
    u = W / 60.0                              # 60x30 단위
    lab = Image.new("L", (W, H), 0)           # 0 파랑
    d = ImageDraw.Draw(lab)
    def band(width, val):                     # 대각선 띠 두 개
        for a, b in (((0, 0), (W, H)), ((0, H), (W, 0))):
            d.line([a, b], fill=val, width=int(width * u * 1.15))
    band(6, 1)                                # 흰 대각 띠 (St Andrew)
    band(2, 2)                                # 붉은 가는 대각 띠 (St Patrick)
    d.rectangle([0, int(H / 2 - 5 * u), W, int(H / 2 + 5 * u)], fill=1)   # 흰 십자
    d.rectangle([int(W / 2 - 5 * u), 0, int(W / 2 + 5 * u), H], fill=1)
    d.rectangle([0, int(H / 2 - 3 * u), W, int(H / 2 + 3 * u)], fill=3)   # 붉은 십자
    d.rectangle([int(W / 2 - 3 * u), 0, int(W / 2 + 3 * u), H], fill=3)
    L = np.array(lab)
    edge = np.zeros_like(L, bool)
    edge[:-1] |= L[:-1] != L[1:]
    edge[:, :-1] |= L[:, :-1] != L[:, 1:]
    lwp = lw if lw else max(3, w / 150)
    r = max(1, int(lwp * S / 2))
    edge = ndi.binary_dilation(edge, iterations=r)
    out = np.where(edge, 0, 255).astype(np.uint8)
    im = Image.fromarray(out).convert("RGB")
    ImageDraw.Draw(im).rectangle([0, 0, W - 1, H - 1], outline="black", width=int(lwp * S))
    return im.resize((w, h), Image.LANCZOS)


if __name__ == "__main__":
    draw_unionjack(720).save("/tmp/uj.png")
