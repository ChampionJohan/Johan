#!/usr/bin/env python3
"""Kapi's World Trip 에피소드용 노래 모음 (자작). 뽀로로처럼 장면마다 다른 곡: 단순 반복·신나는·따라 부르기 쉬운 후크.
  chase    "Follow That Bird!"          추격 장면용, 140 bpm
  paddle   "Paddle Paddle Splash!"      보트·래프팅, 110 bpm
  sleepy   "Sleepy Little Star"         자장가, 66 bpm (오르골)
  friends  "Friends Are the Best!"      엔딩 합창, 120 bpm
사용: python3 tools/kapi_songs.py OUT_DIR   (chase.wav paddle.wav sleepy.wav friends.wav 생성)"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import kapi_theme as kt
from kapi_theme import Mix, SR, mtof, lead, soft_pad, voice_shout, chant_group


def setup(bpm, prog):
    kt.BPM = bpm; kt.BEAT = 60 / bpm; kt.EIGHTH = kt.BEAT / 2; kt.BAR = 4 * kt.BEAT; kt.PROG = prog
    return kt.BEAT, kt.EIGHTH, kt.BAR


def newmix(bars, extra=3):
    m = Mix(); m.a = np.zeros(int((bars * kt.BAR + extra) * SR) + SR, np.float32)
    return m


def melody(m, t0, notes, g=0.22):
    for pos, midi, ln in notes:
        m.add(t0 + pos * kt.EIGHTH, lead(midi, ln * kt.EIGHTH * 1.05, g))


def chase(path):
    BEAT, EIGHTH, BAR = setup(140, [([52, 55, 59], 40), ([50, 54, 57], 38), ([48, 52, 55], 36), ([50, 54, 57], 38)])
    bars = 16; m = newmix(bars)
    hook = [(0, 76, 1), (1, 76, 1), (2, 79, 2), (4, 76, 1), (5, 76, 1), (6, 74, 2),
            (8, 72, 1), (9, 72, 1), (10, 76, 2), (12, 74, 1), (13, 74, 1), (14, 71, 2),
            (16, 76, 1), (17, 76, 1), (18, 79, 2), (20, 81, 1), (21, 79, 1), (22, 76, 2),
            (24, 74, 1), (25, 76, 1), (26, 74, 1), (27, 71, 1), (28, 76, 4)]
    kt.comp(m, 0, bars, claps=True)
    for r in range(bars // 4):
        melody(m, r * 4 * BAR, hook)
        chant_group(m, r * 4 * BAR + 1.5 * BEAT, "Follow that bird!", whos=("Kapi", "Coco", "Rami") if r % 2 == 0 else ("Kimmy", "Panny", "Bana"))
        voice_shout(m, r * 4 * BAR + 3.2 * BAR + 0.1, "Fly, fly, fly!", "Panny" if r % 2 == 0 else "Jjinny")
        m.whoosh(r * 4 * BAR + 3 * BAR + 3 * BEAT, 0.6) if hasattr(m, "whoosh") else None
    m.riser(bars * BAR - BAR, BAR, 0.5)
    m.save(path, drive=1.5)


def paddle(path):
    BEAT, EIGHTH, BAR = setup(110, [([53, 57, 60], 41), ([58, 62, 65], 34), ([48, 52, 55], 36), ([53, 57, 60], 41)])
    bars = 16; m = newmix(bars)
    hook = [(0, 69, 1), (2, 72, 1), (4, 69, 1), (6, 67, 2), (8, 69, 1), (10, 72, 1), (12, 74, 2), (14, 72, 2),
            (16, 69, 1), (18, 72, 1), (20, 69, 1), (22, 67, 2), (24, 65, 2), (26, 67, 2), (28, 69, 4)]
    kt.comp(m, 0, bars, claps=False, kick_every=False)
    for r in range(bars // 4):
        melody(m, r * 4 * BAR, hook, 0.2)
        chant_group(m, r * 4 * BAR + 0.0, "Paddle, paddle!", whos=("Rami", "Bana") if r % 2 == 0 else ("Coco", "Jjinny"))
        chant_group(m, r * 4 * BAR + 2 * BAR, "Splash!", whos=("Kapi", "Kimmy", "Panny"))
    m.save(path, drive=1.5)


def sleepy(path):
    BEAT, EIGHTH, BAR = setup(66, [([60, 64, 67], 36), ([57, 60, 64], 33), ([53, 57, 60], 29), ([55, 59, 62], 31)])
    bars = 8; m = newmix(bars, 4)
    hook = [(0, 76, 2), (2, 79, 2), (4, 76, 2), (6, 72, 2), (8, 74, 2), (10, 76, 2), (12, 74, 4),
            (16, 72, 2), (18, 76, 2), (20, 79, 2), (22, 81, 2), (24, 79, 2), (26, 76, 2), (28, 72, 4)]
    for b in range(bars):
        chord, root = kt.PROG[b % 4]; tb = b * BAR
        for k in range(8):
            m.add(tb + k * EIGHTH, m.tone(mtof(chord[k % 3] + 12), 0.9, 0.12, 4))
        m.add(tb, soft_pad(chord, BAR, 0.05))
        m.bass(tb, mtof(root), BAR * 0.8, 0.22)
    for r in range(bars // 4):
        for pos, midi, ln in hook:
            m.add(r * 4 * BAR + pos * EIGHTH, m.tone(mtof(midi + 12), ln * EIGHTH * 1.4, 0.2, 5))
        voice_shout(m, r * 4 * BAR + 0.5, "La la la, sleepy star", "Bana", speed=0.75, kid=1.0)
        voice_shout(m, r * 4 * BAR + 2 * BAR, "Close your eyes, little star", "Kimmy", speed=0.75, kid=1.0)
    m.sparkle(bars * BAR - 1, (1568, 1976, 2349), 0.2)
    m.save(path, drive=1.2)


def friends(path):
    BEAT, EIGHTH, BAR = setup(120, [([55, 59, 62], 43), ([48, 52, 55], 36), ([50, 54, 57], 38), ([55, 59, 62], 43)])
    bars = 16; m = newmix(bars)
    hook = [(0, 67, 1), (1, 69, 1), (2, 71, 1), (3, 74, 2), (5, 71, 1), (6, 69, 2),
            (8, 67, 1), (9, 69, 1), (10, 71, 1), (11, 76, 2), (13, 74, 1), (14, 71, 2),
            (16, 72, 1), (17, 72, 1), (18, 74, 1), (19, 76, 2), (21, 74, 1), (22, 72, 2),
            (24, 71, 2), (26, 74, 2), (28, 79, 4)]
    kt.comp(m, 0, bars, claps=True)
    for r in range(bars // 4):
        melody(m, r * 4 * BAR, hook)
        chant_group(m, r * 4 * BAR + 0.5 * BEAT, "Friends! Friends!", whos=("Kapi", "Coco", "Kimmy", "Panny"))
        chant_group(m, r * 4 * BAR + 2 * BAR + 0.5 * BEAT, "Friends are the best!", whos=("Kapi", "Coco", "Kimmy", "Panny", "Bana", "Jjinny", "Rami"))
    m.boom(bars * BAR - 0.2, 0.5)
    m.save(path, drive=1.5)


if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for name, fn in (("chase", chase), ("paddle", paddle), ("sleepy", sleepy), ("friends", friends)):
        fn(os.path.join(out, name + ".wav")); print("saved", name)
