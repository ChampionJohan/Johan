#!/usr/bin/env python3
"""붙여 넣기용 캐릭터 그림(characters/cutouts/) 만들기.
- coco_happy: 소개 그림의 코코에 생기 있는 표정(반짝이는 큰 눈, 벌린 웃는 입, 볼 터치)을 그려 넣음
사용: python3 tools/make_cutouts.py
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_belongs_ring import cut  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
K = 4


def draw(img, fn):
    big = cv2.resize(img, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
    fn(big)
    img[:] = cv2.resize(big, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_AREA)


def silhouette(c):
    ink = (c < 160).astype(np.uint8)
    sil = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    cs, _ = cv2.findContours(sil, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    m = np.zeros_like(sil)
    cv2.drawContours(m, cs, -1, 255, -1)
    return m


def coco_happy():
    g = cv2.imread(os.path.join(ROOT, "characters", "intro.png"), cv2.IMREAD_GRAYSCALE)
    c = cut(g, (326, 172, 642, 668))
    c[178:196, 104:146] = 255                     # 원래의 작은 입 지우기
    for ex in (58, 185):                          # 원래의 점 눈 지우기(속눈썹은 남김)
        cv2.circle(c, (ex, 114), 9, 255, -1)

    def face(b):
        P = lambda x, y: (int(x * K), int(y * K))
        for ex in (59, 185):                      # 반짝이는 큰 눈
            cv2.circle(b, P(ex, 117), 13 * K, 0, -1, cv2.LINE_AA)
            cv2.circle(b, P(ex + 4.5, 111.5), int(4.6 * K), 255, -1, cv2.LINE_AA)
            cv2.circle(b, P(ex - 4.5, 122.5), int(2.2 * K), 255, -1, cv2.LINE_AA)
        m = np.zeros_like(b)                      # 벌린 웃는 입 (D 모양)
        cv2.ellipse(m, P(124, 182), (18 * K, 16 * K), 0, 0, 180, 255, -1, cv2.LINE_AA)
        cv2.rectangle(m, P(106, 181), P(142, 183), 255, -1)
        b[m > 0] = 255
        cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(b, cs, -1, 0, int(3.2 * K), cv2.LINE_AA)
        cv2.ellipse(b, P(124, 196), (8 * K, 4 * K), 0, 180, 360, 0, int(2.5 * K), cv2.LINE_AA)   # 혀
        for bx in (34, 211):                      # 볼 터치
            cv2.circle(b, P(bx, 160), 12 * K, 0, int(3 * K), cv2.LINE_AA)
    draw(c, face)
    out = os.path.join(ROOT, "characters", "cutouts")
    os.makedirs(out, exist_ok=True)
    cv2.imwrite(os.path.join(out, "coco_happy.png"), c)
    cv2.imwrite(os.path.join(out, "coco_happy_mask.png"), silhouette(c))
    print("저장: coco_happy", c.shape)


def save(name, c):
    out = os.path.join(ROOT, "characters", "cutouts")
    os.makedirs(out, exist_ok=True)
    cv2.imwrite(os.path.join(out, name + ".png"), c)
    cv2.imwrite(os.path.join(out, name + "_mask.png"), silhouette(c))
    print("저장:", name, c.shape)


def open_mouth(b, cx, top, rx, ry, tongue=True):
    """D 모양으로 크게 벌린 웃는 입(위는 곧은 선, 아래는 둥글게) + 혀."""
    P = lambda x, y: (int(x * K), int(y * K))
    m = np.zeros_like(b)
    cv2.ellipse(m, P(cx, top), (int(rx * K), int(ry * K)), 0, 0, 180, 255, -1, cv2.LINE_AA)
    b[m > 0] = 255
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(b, cs, -1, 0, int(3.2 * K), cv2.LINE_AA)
    if tongue:
        cv2.ellipse(b, P(cx, top + ry * 0.85), (int(rx * 0.45 * K), int(ry * 0.3 * K)), 0, 180, 360, 0, int(2.5 * K), cv2.LINE_AA)


def intro_cut(name):
    g = cv2.imread(os.path.join(ROOT, "characters", "intro.png"), cv2.IMREAD_GRAYSCALE)
    from make_belongs_ring import CHARS
    return cut(g, dict(CHARS)[name])


def jjinny_happy():
    """찌니: 작은 부리 → 활짝 벌린 부리(웃으며 노래하듯)."""
    c = intro_cut("Jjinny")
    c[166:203, 118:170] = 255                     # 원래 부리 지우기

    def face(b):
        P = lambda x, y: (int(x * K), int(y * K))
        # 윗부리: 둥근 삼각형
        pts = np.array([P(124, 178), P(143, 166), P(162, 178)], np.int32)
        m = np.zeros_like(b)
        cv2.ellipse(m, P(143, 178), (19 * K, 10 * K), 0, 180, 360, 255, -1, cv2.LINE_AA)
        b[m > 0] = 255
        cv2.ellipse(b, P(143, 178), (19 * K, 10 * K), 0, 180, 360, 0, int(3.2 * K), cv2.LINE_AA)
        cv2.line(b, P(124, 178), P(162, 178), 0, int(3.2 * K), cv2.LINE_AA)
        del pts
        open_mouth(b, 143, 181, 15, 15)           # 아랫부리(벌린 입)
    draw(c, face)
    save("jjinny_happy", c)


def bana_happy():
    """바나: 작은 미소 → 활짝 벌린 웃는 입."""
    c = intro_cut("Bana")
    c[200:222, 106:146] = 255                     # 원래 입 지우기
    draw(c, lambda b: open_mouth(b, 125, 203, 14, 13))
    save("bana_happy", c)


def jjinny_wow():
    """찌니: 큰 나무를 올려다보며 놀란 얼굴(동그랗게 벌린 부리, 올라간 눈썹)."""
    c = intro_cut("Jjinny")
    c[166:203, 118:170] = 255

    def face(b):
        P = lambda x, y: (int(x * K), int(y * K))
        m = np.zeros_like(b)
        cv2.ellipse(m, P(143, 177), (16 * K, 8 * K), 0, 180, 360, 255, -1, cv2.LINE_AA)
        b[m > 0] = 255
        cv2.ellipse(b, P(143, 177), (16 * K, 8 * K), 0, 180, 360, 0, int(3.2 * K), cv2.LINE_AA)
        cv2.line(b, P(127, 177), P(159, 177), 0, int(3.2 * K), cv2.LINE_AA)
        m = np.zeros_like(b)                       # 동그랗게 벌린 아랫부리 "오!"
        cv2.ellipse(m, P(143, 191), (10 * K, 12 * K), 0, 0, 360, 255, -1, cv2.LINE_AA)
        b[m > 0] = 255
        cv2.ellipse(b, P(143, 191), (10 * K, 12 * K), 0, 0, 360, 0, int(3.2 * K), cv2.LINE_AA)
        for ex in (91, 195):                       # 높이 올라간 눈썹
            cv2.ellipse(b, P(ex, 140), (13 * K, 6 * K), 0, 200, 340, 0, int(3 * K), cv2.LINE_AA)
    draw(c, face)
    save("jjinny_wow", c)


if __name__ == "__main__":
    jjinny_wow()
    coco_happy()
    jjinny_happy()
    bana_happy()
