#!/usr/bin/env python3
"""KAPI ADVENTURE 주제곡 5곡 (자작, 따라 부르기 쉬운 단순 반복 + 이름만 바꿔 계속 반복하는 구조).
  1 theme    "Kapi Kapi Adventure!"   메인 주제곡, 124 bpm   (Kapi, Kapi, go go go! → Rami, Rami … 이름만 바뀜)
  2 treasure "Find, Find, Find!"      보물 찾기, 112 bpm
  3 run      "Run, Run, Run Away!"    추격, 144 bpm
  4 tiptoe   "Tip-Toe, Tip-Toe"       살금살금, 92 bpm
  5 together "Together, Together!"    엔딩, 120 bpm
사용: python3 -I tools/kapi_adventure_songs.py OUT_DIR"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kapi_theme as kt
from kapi_theme import voice_shout, chant_group
from kapi_songs import setup, newmix, melody

ALL = ("Kapi", "Coco", "Kimmy", "Panny", "Bana", "Jjinny", "Rami")
CAST = ["Kapi", "Rami", "Jjinny", "Philemon", "Tabitha", "Rocco", "Bruno"]  # 이름이 돌아가며 불림


def verse_song(path, bpm, prog, hook, line, tail, bars=16, claps=True, g=0.22, kick=True):
    """4마디 단위로 같은 후렴을 반복. 매 라운드 이름만 바꿈: '<이름>, <이름>, <line>' 다음에 모두 '<tail>'."""
    BEAT, EIGHTH, BAR = setup(bpm, prog); m = newmix(bars)
    kt.comp(m, 0, bars, claps=claps, kick_every=kick)
    for r in range(bars // 4):
        t = r * 4 * BAR; who = CAST[r % len(CAST)]
        melody(m, t, hook, g)
        voice_shout(m, t + 0.2, f"{who}, {who},", ALL[r % 7] if who in ALL else "Kapi")
        chant_group(m, t + BAR, line, whos=ALL[:3] if r % 2 == 0 else ALL[3:])
        chant_group(m, t + 3 * BAR, tail, whos=ALL)
    m.riser(bars * BAR - BAR, BAR, 0.4); m.save(path, drive=1.5)


HOOK = [(0, 72, 1), (1, 72, 1), (2, 76, 2), (4, 72, 1), (5, 72, 1), (6, 79, 2),
        (8, 77, 1), (9, 77, 1), (10, 76, 2), (12, 74, 1), (13, 74, 1), (14, 72, 2),
        (16, 72, 1), (17, 76, 1), (18, 79, 2), (20, 77, 1), (21, 76, 1), (22, 74, 2), (24, 72, 4)]
SONGS = {
    "theme": dict(bpm=124, prog=[([48, 52, 55], 36), ([53, 57, 60], 41), ([55, 59, 62], 43), ([48, 52, 55], 36)],
                  hook=HOOK, line="Go, go, go!", tail="Kapi Adventure!"),
    "treasure": dict(bpm=112, prog=[([50, 53, 57], 38), ([46, 50, 53], 34), ([48, 52, 55], 36), ([50, 53, 57], 38)],
                     hook=[(0, 69, 1), (2, 69, 1), (4, 72, 2), (8, 74, 1), (10, 74, 1), (12, 72, 2), (16, 69, 1), (18, 72, 1), (20, 76, 2), (24, 74, 2), (28, 69, 4)],
                     line="Find, find, find!", tail="Treasure, treasure!", claps=False),
    "run": dict(bpm=144, prog=[([52, 55, 59], 40), ([50, 54, 57], 38), ([48, 52, 55], 36), ([50, 54, 57], 38)],
                hook=[(0, 76, 1), (1, 76, 1), (2, 79, 2), (4, 76, 1), (5, 76, 1), (6, 81, 2), (8, 79, 1), (9, 79, 1), (10, 76, 2), (12, 74, 1), (13, 74, 1), (14, 71, 2), (16, 76, 8)],
                line="Run, run, run!", tail="Run away!"),
    "tiptoe": dict(bpm=92, prog=[([57, 60, 63], 45), ([56, 59, 62], 44), ([57, 60, 63], 45), ([56, 59, 62], 44)],
                   hook=[(0, 69, 1), (2, 72, 1), (4, 69, 1), (6, 66, 2), (8, 69, 1), (10, 72, 1), (12, 69, 1), (14, 66, 2), (16, 64, 4)],
                   line="Tip-toe, tip-toe!", tail="Shh, shh, shh!", claps=False, kick=False, g=0.16),
    "together": dict(bpm=120, prog=[([48, 52, 55], 36), ([55, 59, 62], 43), ([57, 60, 64], 45), ([53, 57, 60], 41)],
                     hook=[(0, 79, 1), (1, 79, 1), (2, 84, 2), (4, 83, 1), (5, 81, 1), (6, 79, 2), (8, 77, 1), (9, 79, 1), (10, 81, 2), (12, 79, 1), (13, 77, 1), (14, 76, 2), (16, 72, 8)],
                     line="Together, together!", tail="Hooray!"),
}
if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for n, c in SONGS.items():
        verse_song(os.path.join(out, n + ".wav"), c["bpm"], c["prog"], c["hook"], c["line"], c["tail"],
                   claps=c.get("claps", True), g=c.get("g", 0.22), kick=c.get("kick", True)); print("saved", n)
