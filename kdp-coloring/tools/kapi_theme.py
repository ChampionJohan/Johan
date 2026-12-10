#!/usr/bin/env python3
"""Kapi's World Trip 주제곡 (자작, 저작권 없음). 124bpm, G장조, 약 85초.
구성: 인트로(챈트) - 벌스 - 후렴(훅) - 브리지 - 마지막 후렴(반음 2개 위로 전조) - 아웃트로.
사용: python3 tools/kapi_theme.py out.wav        (--short: 후렴만 20초 스팅)
가사(챈트): 'Kapi's World Trip! Hey! / Friends, World, Stars! / Let's go go go!'"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import short_engine as se
from short_engine import Mix, SR

BPM = 124
BEAT = 60 / BPM
EIGHTH = BEAT / 2
BAR = 4 * BEAT


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def lead(m, d, g=0.22, vib=True):
    f = mtof(m)
    t = np.arange(int(d * SR)) / SR
    ph = 2 * np.pi * f * t + (0.012 * np.sin(2 * np.pi * 5.5 * t) * np.minimum(1, t / 0.25) * 2 * np.pi * f / 40 if vib else 0)
    w = sum(np.sin(ph * h) / h ** 1.3 for h in (1, 2, 3, 4, 5, 6))
    env = np.minimum(1, t / 0.006) * np.exp(-t * 1.6) * np.minimum(1, (d - t) / 0.04 + 0.0)
    return (w * env * g * 0.5).astype(np.float32)


def soft_pad(chord, d, g=0.05):
    t = np.arange(int(d * SR)) / SR
    env = np.minimum(1, t / 0.15) * np.minimum(1, (d - t) / 0.2)
    return (sum(np.sin(2 * np.pi * mtof(m) * t) + 0.4 * np.sin(2 * np.pi * mtof(m) * 2 * t) for m in chord) * env * g).astype(np.float32)


# 코일 진행 (G Em C D), 코드 구성음, 베이스 루트
PROG = [([55, 59, 62], 43), ([52, 55, 59], 40), ([48, 52, 55], 36), ([50, 54, 57], 38)]  # (코드톤 midi, 루트 midi)

# 훅(후렴 4마디): (8분음표 위치, midi, 길이)
HOOK = [
    (0, 67, 1), (1, 67, 1), (2, 69, 1), (3, 71, 2), (5, 74, 1), (6, 71, 1), (7, 69, 1),
    (8, 67, 1), (9, 67, 1), (10, 69, 1), (11, 71, 2), (13, 76, 2), (15, 74, 1),
    (16, 72, 1), (17, 72, 1), (18, 71, 1), (19, 69, 2), (21, 71, 1), (22, 72, 1), (23, 74, 1),
    (24, 74, 3), (27, 71, 1), (28, 69, 2), (30, 67, 2),
]
# 벌스 멜로디(느슨하고 톡톡 튀는 4마디)
VERSE = [
    (0, 71, 1), (2, 74, 1), (3, 71, 1), (5, 69, 1), (6, 67, 2),
    (8, 69, 1), (10, 71, 1), (11, 69, 1), (13, 67, 1), (14, 64, 2),
    (16, 67, 1), (18, 72, 1), (19, 71, 1), (21, 69, 1), (22, 67, 2),
    (24, 69, 2), (26, 71, 1), (27, 69, 1), (28, 74, 3),
]


def play_melody(m, t0, notes, shift=0, g=0.22, up=0):
    for pos, midi, ln in notes:
        m.add(t0 + pos * EIGHTH, lead(midi + shift + up, ln * EIGHTH * 1.05, g))


def comp(m, t0, bars, shift=0, drums=True, arp=True, kick_every=True, claps=False):
    for b in range(bars):
        chord, root = PROG[b % 4]
        tb = t0 + b * BAR
        if arp:
            seq = [0, 1, 2, 1, 2, 1, 0, 1]
            for k in range(8):
                m.pluck(tb + k * EIGHTH, mtof(chord[seq[k]] + 12 + shift), 0.25, 0.14)
        # 베이스: 싱코페이션
        for pos, oct_ in ((0, 0), (1.5, 0), (2, 0), (3.25, 12)):
            m.bass(tb + pos * BEAT, mtof(root + shift + oct_), BEAT * 0.4, 0.55)
        if drums:
            for k in range(4):
                if kick_every or k in (0, 2):
                    m.kick(tb + k * BEAT, 0.8)
                if k in (1, 3):
                    m.snare(tb + k * BEAT, 0.34)
                    if claps:
                        m.snare(tb + k * BEAT + 0.012, 0.18)
            for k in range(8):
                m.hat(tb + k * EIGHTH + EIGHTH / 2, 0.08 + 0.05 * (k % 2 == 0), 0.04)
        m.add(tb, soft_pad([c + shift for c in chord], BAR, 0.045))


def voice_shout(m, t0, text, who, speed=1.1, kid=1.08):
    v = {"Kapi": "am_liam", "Coco": "af_nova", "Kimmy": "af_sky", "Bana": "af_jessica", "Jjinny": "am_eric", "Rami": "am_puck", "Panny": "af_heart"}[who]
    return m.voice(t0, text, voice=v, speed=speed, kid=kid)


def chant_group(m, t0, text, whos=("Kapi", "Coco", "Rami", "Panny")):
    for w in whos:
        voice_shout(m, t0, text, w)


def render(path, short=False):
    total_bars = 4 + 8 + 8 + 4 + 8 + 2
    dur = (20 if short else total_bars * BAR + 3)
    m = Mix()
    m.a = np.zeros(int(dur * SR) + SR, np.float32)
    if short:                                   # 후렴만 (스팅/쇼츠용)
        t = 0.0
        comp(m, t, 4, claps=True)
        play_melody(m, t, HOOK)
        comp(m, t + 4 * BAR, 4, claps=True)
        play_melody(m, t + 4 * BAR, HOOK, up=0)
        chant_group(m, t + 3.2 * BAR, "Kapi's World Trip!")
        m.save(path, drive=1.6)
        return dur
    t = 0.0
    # 인트로 4마디: 심장박동 + 챈트
    for b in range(4):
        tb = t + b * BAR
        for k in range(4):
            m.kick(tb + k * BEAT, 0.5 + 0.1 * b)
        if b >= 2:
            for k in range(8):
                m.hat(tb + k * EIGHTH + EIGHTH / 2, 0.08, 0.04)
        m.add(tb, soft_pad(PROG[b % 4][0], BAR, 0.05))
    voice_shout(m, t + 0.2, "Ka pi!", "Kapi"); voice_shout(m, t + 1.0, "Ka pi!", "Coco")
    voice_shout(m, t + 2.0 * BAR / 2, "World Trip!", "Panny", speed=1.0)
    voice_shout(m, t + 2 * BAR + 0.1, "Let's go!", "Rami")
    m.riser(t + 3 * BAR, BAR, 0.5)
    t += 4 * BAR
    # 벌스 8마디
    comp(m, t, 8, drums=True, arp=True, kick_every=False)
    play_melody(m, t, VERSE, g=0.18)
    play_melody(m, t + 4 * BAR, VERSE, g=0.18, up=0)
    t += 8 * BAR
    # 후렴 1 (8마디): 훅 2회
    m.boom(t, 0.6)
    comp(m, t, 8, claps=True)
    play_melody(m, t, HOOK)
    play_melody(m, t + 4 * BAR, HOOK, up=12 if False else 0)
    chant_group(m, t + 3 * BAR + 1.0 * BEAT, "Kapi's World Trip!")
    chant_group(m, t + 7 * BAR + 1.0 * BEAT, "Friends, World, Stars!", whos=("Kapi", "Coco", "Kimmy", "Panny"))
    t += 8 * BAR
    # 브리지 4마디: 드럼 빼고 반짝이는 오르골 + 콜앤리스폰스
    for b in range(4):
        chord, root = PROG[b % 4]
        tb = t + b * BAR
        for k in range(8):
            m.add(tb + k * EIGHTH, m.tone(mtof(chord[k % 3] + 24), 0.6, 0.18, 4))
        m.bass(tb, mtof(root), BAR * 0.9, 0.35)
        m.add(tb, soft_pad(chord, BAR, 0.06))
        for k in range(4):
            if b >= 2:
                m.hat(tb + k * BEAT, 0.12, 0.05)
    voice_shout(m, t + 0.3, "Hey, Panny!", "Kapi"); voice_shout(m, t + BAR + 0.3, "Hey, Rami!", "Coco")
    voice_shout(m, t + 2 * BAR + 0.3, "Hey, Jjinny!", "Kimmy"); voice_shout(m, t + 3 * BAR - 0.2, "Ready? Go!", "Panny")
    m.riser(t + 2 * BAR, 2 * BAR, 0.6)
    t += 4 * BAR
    # 마지막 후렴 8마디 (전조 +2)
    m.boom(t, 0.9)
    comp(m, t, 8, shift=2, claps=True)
    play_melody(m, t, HOOK, shift=2)
    play_melody(m, t + 4 * BAR, HOOK, shift=2, up=12)
    chant_group(m, t + 3 * BAR + 1.0 * BEAT, "Kapi's World Trip!", whos=("Kapi", "Coco", "Rami", "Panny", "Kimmy", "Bana"))
    chant_group(m, t + 7 * BAR + 1.0 * BEAT, "Friends, World, Stars!", whos=("Kapi", "Coco", "Kimmy", "Panny", "Bana", "Jjinny", "Rami"))
    t += 8 * BAR
    # 아웃트로
    m.boom(t, 0.5)
    for k, n in enumerate((79, 83, 86, 91)):
        m.add(t + k * EIGHTH * 1.5, m.tone(mtof(n), 1.2, 0.25, 3))
    m.sparkle(t + 1.0, (1568, 1976, 2349, 3136), 0.25)
    voice_shout(m, t + 1.6, "Kapi's World Trip!", "Kapi", speed=1.0)
    m.save(path, drive=1.5)
    return total_bars * BAR


if __name__ == "__main__":
    out = sys.argv[1]
    print("saved", out, round(render(out, "--short" in sys.argv), 1), "s")
