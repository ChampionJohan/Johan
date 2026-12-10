#!/usr/bin/env python3
"""미국편 에피소드: 15초 클립 12개 -> 가로 1920x1080 한 편. 자작 주제곡을 장면에 맞춰 편곡해 깔고 최소 대사만 넣는다.
사용: python3 tools/make_episode.py longform/usa/ep OUT.mp4"""
import os, subprocess, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import kapi_theme as kt
from short_engine import Mix, SR

folder, out = sys.argv[1], sys.argv[2]
SONG_DIR = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "music", "songs")
ORDER = ["c01", "c02", "n1", "n8", "c03", "n2", "c04", "c05", "n3", "c06", "n4", "c07", "n5", "c08", "c09", "c10", "n6", "c11", "n7", "c12"]
clips = [os.path.join(folder, n + ".mp4") for n in ORDER]
N = len(clips)
XF = 0.4
durs = [float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", c])) for c in clips]
starts = [sum(durs[:i]) - i * XF for i in range(N)]
total = starts[-1] + durs[-1]
print("total", round(total, 1))

# 1) 영상: xfade 체인 + 오디오 acrossfade 체인
inp = []
for c in clips:
    inp += ["-i", c]
fc = []
for i in range(N):
    fc.append(f"[{i}:v]scale=1920:1080:flags=lanczos,fps=24,setsar=1,format=yuv420p[v{i}]")
    fc.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo[a{i}]")
cur = "v0"; acur = "a0"
for i in range(1, N):
    off = starts[i]
    fc.append(f"[{cur}][v{i}]xfade=transition=fade:duration={XF}:offset={off:.3f}[x{i}]"); cur = f"x{i}"
    fc.append(f"[{acur}][a{i}]acrossfade=d={XF}:c1=tri:c2=tri[b{i}]"); acur = f"b{i}"
tmp = out + ".v.mp4"
subprocess.check_call(["ffmpeg", "-y", "-v", "error", *inp, "-filter_complex", ";".join(fc), "-map", f"[{cur}]", "-map", f"[{acur}]",
                       "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", tmp])

# 2) 음악: 주제곡 조각 + 감정 장면용 잔잔한 곡
theme = kt.render("/tmp/_theme.wav") if not os.path.exists("/tmp/_theme.wav") else None
with wave.open("/tmp/_theme.wav") as w:
    th = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 30000
BAR = kt.BAR


def song(name, t0=0.0, t1=None):
    """tools/kapi_songs.py 가 만든 노래 wav (SONG_DIR 안)에서 [t0,t1) 초 구간"""
    with wave.open(os.path.join(SONG_DIR, name + ".wav")) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 30000
    return x[int(t0 * SR): int((t1 if t1 else len(x) / SR) * SR)]


def sl(b0, b1):
    return th[int(b0 * BAR * SR): int(b1 * BAR * SR)]


def soft(dur, mood, g):
    m = Mix(); m.a = np.zeros(int(dur * SR) + SR, np.float32); m.music(dur=dur, g=g, mood=mood)
    return m.a[: int(dur * SR)]


def fit(x, dur):
    n = int(dur * SR)
    x = x[:n] if len(x) >= n else np.pad(x, (0, n - len(x)))
    f = int(0.5 * SR)
    x = x.copy(); x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
    return x


def seg_time(i0, i1):          # 클립 i0부터 i1 직전까지의 길이(초)
    return starts[i1] - starts[i0] if i1 < N else total - starts[i0]


music = np.zeros(int((total + 2) * SR), np.float32)


def put(t0, x, g=1.0):
    i = int(t0 * SR); music[i:i + len(x)] += x[: len(music) - i] * g


S = starts
put(S[0], fit(sl(0, 12), 24))                                   # 인트로+벌스
put(S[1] + 9, fit(sl(12, 20), S[2] - S[1] - 9 + 0.5))                            # 후렴 (택시~타임스스퀘어)
put(S[2], fit(song("chase"), S[4] - S[2] + 1))                  # 타임스스퀘어·푸드카트: 추격 노래 "Follow That Bird!"
put(S[4], fit(sl(4, 12), 15.5))                                 # 피자 가게: 벌스
put(S[5], fit(song("paddle", 0, 15.5), S[6] - S[5] + 1))       # 보트: "Paddle Paddle Splash!"
put(S[6], fit(sl(20, 24), 7.7)); put(S[6] + 8, fit(sl(24, 32), 15.5))   # 경기장: 브리지+마지막 후렴
put(S[7], fit(sl(12, 20), 15.5))                                # 촬영장
put(S[8], fit(song("chase", 8, 24), seg_time(8, 9) + 1))       # 롤러코스터: 추격 노래 후렴
put(S[9], fit(soft(seg_time(9, 10), "lullaby", 0.45), seg_time(9, 10)))     # 협곡 다리: 잔잔
put(S[10], fit(song("paddle", 8, 24), seg_time(10, 11) + 1))   # 래프팅: 패들 노래
put(S[11], fit(sl(24, 32), seg_time(11, 12) + 1))              # 간헐천 발사
put(S[12], fit(soft(seg_time(12, 13), "dreamy", 0.4), seg_time(12, 13)))   # 삼나무 숲
put(S[13], fit(soft(seg_time(13, 14), "dreamy", 0.4), seg_time(13, 14)))   # 안개
put(S[14], fit(soft(seg_time(14, 16), "lullaby", 0.5), seg_time(14, 16)))  # 둥지 발견~선물
put(S[16], fit(song("sleepy", 0, 16), seg_time(16, 17) + 1))   # 자장가: "Sleepy Little Star"
put(S[17], fit(sl(24, 34), seg_time(17, 18) + 2))              # 로켓: 피날레
put(S[18], fit(song("friends", 0, 36), seg_time(18, N) + 1))   # 첫 비행~엔딩: "Friends Are the Best!"
# 3) 최소 대사 (화면에 보이는 인물만)
m = Mix(); m.a = np.zeros(int((total + 2) * SR), np.float32)
LINES = [(S[0] + 10.0, "My star!", "Panny"), (S[0] + 13.4, "Follow that bird!", "Kapi"),
         (S[2] + 12.0, "There it is!", "Rami"),
         (S[6] + 13.6, "Touchdown?", "Kapi"), (S[9] + 11.6, "Thank you, Kapi.", "Kimmy"),
         (S[15] + 3.2, "It's yours.", "Panny"), (S[18] + 6.5, "You can do it!", "Kapi"),
         (S[17] + 11.0, "Thank you!", "Panny"), (S[19] + 2.0, "Friends are the best.", "Kapi")]
for t0, text, who in LINES:
    v, sp, pt = {"Kapi": ("am_liam", 1.0, 1.0), "Panny": ("af_heart", 1.08, 1.10), "Kimmy": ("af_sky", 1.0, 1.07), "Rami": ("am_puck", 1.10, 1.12)}[who]
    m.voice(t0, text, voice=v, speed=sp, kid=pt)
voice = m.a[: len(music)]

mx = music * 0.55
mx_len = min(len(mx), len(voice))
bed = mx[:mx_len] + voice[:mx_len] * 1.4
bed = np.tanh(bed * 1.2) / np.tanh(1.2)
wav = out + ".bed.wav"
with wave.open(wav, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((bed / max(1, np.abs(bed).max() / 0.9) * 30000).astype(np.int16).tobytes())
subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-i", wav, "-filter_complex",
                       "[0:a]volume=0.9[a0];[1:a]aformat=channel_layouts=stereo[a1];[a0][a1]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]",
                       "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", out])
os.remove(tmp); os.remove(wav)
print("saved", out)
