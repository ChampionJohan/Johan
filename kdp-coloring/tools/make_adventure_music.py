#!/usr/bin/env python3
"""미국편 1편(별빛 나침반) 자작 배경음악 — 120초, 15초 클립 8개에 맞춘 장면별 구성. 저작권 없는 직접 작곡.
  c1-2 신비(A단조, 느린 피치카토+셀레스타) / c3 코믹 등장 / c4-5 추격(빠른 마림바) /
  c6 따뜻한 오르골(C장조) / c7 살금살금 반전 / c8 희망의 일출(밝은 장조)
사용: python3 -I tools/make_adventure_music.py OUT.wav"""
import sys, wave
import numpy as np

SR = 44100
rng = np.random.default_rng(7)
N = int(120 * SR)
out = np.zeros(N + 5 * SR, np.float32)


def add(t, s, g=1.0):
    i = int(t * SR)
    if i < 0 or i >= len(out): return
    seg = out[i:i + len(s)]; seg += (s[:len(seg)] * g).astype(np.float32)


def hz(m): return 440.0 * 2 ** ((m - 69) / 12)


def tone(f, d, dec, harm=(1, .3, .1), a=0.01):
    t = np.arange(int(d * SR)) / SR
    w = sum(h * np.sin(2 * np.pi * f * (k + 1) * t) for k, h in enumerate(harm))
    return w * np.exp(-t * dec) * np.minimum(1, t / a)


def pluck(m, d=0.5): return tone(hz(m), d, 9, (1, .5, .25, .1), 0.004)           # 피치카토
def marimba(m, d=0.4): return tone(hz(m), d, 12, (1, .0, .35, .0, .1), 0.003)      # 마림바
def bell(m, d=1.6): return tone(hz(m), d, 3.2, (1, .35, .12), 0.006)                # 셀레스타/오르골
def bass(m, d=0.35): return tone(hz(m), d, 7, (1, .4), 0.005)


def pad(ms, d):
    t = np.arange(int(d * SR)) / SR
    env = np.minimum(1, t / 0.8) * np.minimum(1, (d - t) / 0.8)
    return sum(np.sin(2 * np.pi * hz(m) * t) + 0.3 * np.sin(2 * np.pi * hz(m) * 2.003 * t) for m in ms) * env * 0.05


def tick(d=0.04, hp=True):
    n = int(d * SR); x = rng.standard_normal(n)
    if hp: x = np.diff(x, prepend=0)
    return x * np.exp(-np.arange(n) / (SR * d / 4)) * 0.4


def kick(d=0.18):
    t = np.arange(int(d * SR)) / SR
    return np.sin(2 * np.pi * (110 * np.exp(-t * 22) + 40) * t) * np.exp(-t * 18) * 0.7


def bars(t0, bpm, n, chords, fn):
    """chords: [(루트MIDI, [화음MIDI...])] 를 순환, 한 마디=4박. fn(t, beat, root, chord, bar)"""
    b = 60 / bpm
    for k in range(n):
        r, ch = chords[k % len(chords)]
        fn(t0 + k * 4 * b, b, r, ch, k)
    return t0 + n * 4 * b


# ── c1-2 신비 (0~30s): A단조, 느린 90bpm
def mystery(t, b, r, ch, k):
    for j, m in enumerate(ch): add(t + j * b * 0.5, pluck(m + 12, 0.7), 0.55)
    for j, m in enumerate([ch[2], ch[1], ch[0], ch[1]]): add(t + 2 * b + j * b * 0.5, pluck(m + 12, 0.7), 0.5)
    mot = [[81, 84, 88, 86], [84, 83, 81, 79]][k % 2]                          # 모티프(작곡): A C E D / C B A G
    for j, m in enumerate(mot): add(t + j * b, bell(m, 1.8), 0.32)
    add(t, pad([r, ch[1], ch[2]], 4 * b), 1.0)
    add(t, bass(r - 12, 0.6), 0.5)


end = bars(0, 90, 10, [(57, [57, 60, 64]), (53, [53, 57, 60]), (55, [55, 59, 62]), (52, [52, 56, 59])], mystery)

# ── c3 코믹 등장 (30~45s): 100bpm 스타카토 베이스 + 우드블록
def comic(t, b, r, ch, k):
    for j in range(4):
        add(t + j * b, bass(r - 12 + [0, 7, 0, 5][j], 0.2), 0.7)
        add(t + j * b + b / 2, tick(0.03), 0.5)
    for j, m in enumerate([ch[0], ch[2], ch[1], ch[2], ch[0], ch[1], ch[2], ch[1]]): add(t + j * b / 2, marimba(m + 12, 0.25), 0.4)
    add(t + 3 * b, bell(ch[2] + 24, 0.5), 0.25)


bars(30, 100, 6, [(57, [57, 60, 64]), (62, [62, 65, 69]), (59, [59, 62, 65]), (64, [64, 67, 71])], comic)

# ── c4-5 추격 (45~75s): 138bpm 마림바 8분 아르페지오 + 킥/틱
def chase(t, b, r, ch, k):
    for j in range(8):
        m = ch[[0, 1, 2, 1, 0, 2, 1, 2][j]] + 12
        add(t + j * b / 2, marimba(m, 0.22), 0.55)
    for j in range(4):
        if j % 2 == 0: add(t + j * b, kick(), 0.6)
        add(t + j * b + b / 2, tick(0.035), 0.5)
    for j, m in enumerate([r - 12, r - 12, r - 5, r - 12]): add(t + j * b, bass(m, 0.25), 0.6)
    mot = [[88, 86, 84, 86], [88, 91, 88, 84]][k % 2]
    for j, m in enumerate(mot): add(t + j * b, bell(m + 0, 0.9), 0.3)


bars(45, 138, 15, [(57, [57, 60, 64]), (55, [55, 59, 62]), (53, [53, 57, 60]), (52, [52, 56, 59])], chase)

# ── c6 따뜻한 오르골 (75~90s): C장조 70bpm
def tender(t, b, r, ch, k):
    for j in range(8): add(t + j * b / 2, bell(ch[[0, 1, 2, 1][j % 4]] + 12, 1.8), 0.35)
    mel = [[76, 79, 84, 83], [81, 79, 77, 76]][k % 2]
    for j, m in enumerate(mel): add(t + j * b, bell(m, 2.2), 0.4)
    add(t, pad([r, ch[1], ch[2]], 4 * b), 1.3)


bars(75, 70, 4, [(60, [60, 64, 67]), (57, [57, 60, 64]), (53, [53, 57, 60]), (55, [55, 59, 62])], tender)

# ── c7 살금살금 반전 (90~105s): 96bpm 피치카토 타박
def sneaky(t, b, r, ch, k):
    for j in range(4):
        add(t + j * b, pluck(r - 12 + [0, 1, 0, -1][j], 0.3), 0.6)
        if j % 2: add(t + j * b + b / 2, tick(0.03), 0.4)
    for j, m in enumerate([ch[0] + 12, ch[1] + 12, ch[0] + 13, ch[1] + 12]): add(t + b / 2 + j * b, pluck(m, 0.25), 0.4)
    add(t, pad([r, ch[1], ch[2]], 4 * b), 0.6)


bars(90, 96, 6, [(57, [57, 60, 63]), (56, [56, 59, 62])], sneaky)

# ── c8 희망의 일출 (105~120s): 112bpm 밝은 장조
def hope(t, b, r, ch, k):
    for j in range(8): add(t + j * b / 2, marimba(ch[[0, 1, 2, 1, 2, 1, 0, 1][j]] + 12, 0.3), 0.45)
    for j in range(4):
        add(t + j * b, bass(r - 12, 0.35), 0.55)
        if j % 2 == 0: add(t + j * b, kick(), 0.4)
    mel = [[79, 84, 88, 91], [88, 86, 84, 83], [84, 88, 91, 93], [91, 88, 84, 84]][k % 4]
    for j, m in enumerate(mel): add(t + j * b, bell(m, 1.6), 0.38)
    add(t, pad([r, ch[1], ch[2]], 4 * b), 1.2)


bars(105, 112, 7, [(60, [60, 64, 67]), (55, [55, 59, 62]), (57, [57, 60, 64]), (53, [53, 57, 60])], hope)
add(118.0, bell(84, 3.0), 0.5); add(118.0, bell(91, 3.0), 0.4)

# 에코, 페이드, 정규화
for dly, fb in ((0.31, 0.28), (0.57, 0.18)):
    n = int(dly * SR); e = out.copy(); e[n:] += out[:-n] * fb; out = e
a = out[:N]
a *= np.minimum(1, np.arange(N) / (0.8 * SR)) * np.minimum(1, (N - np.arange(N)) / (2.5 * SR))
a /= max(1e-6, float(np.abs(a).max())) / 0.8
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((a * 32000).astype(np.int16).tobytes())
print("saved", sys.argv[1], "%.1fs" % (N / SR))
