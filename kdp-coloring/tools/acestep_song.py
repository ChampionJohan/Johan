#!/usr/bin/env python3
"""ACE-Step 1.5 (MIT, 상업 이용 가능, 무료 HF Space) 로 노래 생성. 가사·장르 설명 → 보컬 포함 mp3.
사용: python3 -I tools/acestep_song.py OUT_PREFIX CAPTION.txt LYRICS.txt [--dur 150] [--bpm 124] [--lang en]
호스트 ace-music-ace-step-v1-5.hf.space 허용 필요. 결과: OUT_PREFIX_1.mp3, _2.mp3 (후보 2개)."""
import sys, shutil
from gradio_client import Client
A = sys.argv; opt = lambda k, d=None: A[A.index(k) + 1] if k in A else d
out, cap, lyr = A[1], open(A[2]).read().strip(), open(A[3]).read().strip()
c = Client("https://ace-music-ace-step-v1-5.hf.space")
r = c.predict("acestep-v15-turbo", "custom", "", "en", cap, lyr, float(opt("--bpm", 0)), "", "", opt("--lang", "en"),
              8, 7.0, True, "-1", None, float(opt("--dur", 150)), 2, None, "", 0.0, -1, "Fill the audio semantic mask based on the given conditions:", 1.0,
              "text2music", False, 0.0, 1.0, 3.0, "ode", "", "mp3", 0.85, True, 2.0, 0, 0.9, "NO USER INPUT", True, True, True,
              False, True, False, False, 0.5, 8, "vocals", [], False, api_name="/generation_wrapper")
n = 0
for p in r[:8]:
    if p:
        n += 1; shutil.copy(p, f"{out}_{n}.mp3"); print("saved", f"{out}_{n}.mp3")
print(r[10] if len(r) > 10 else "")
