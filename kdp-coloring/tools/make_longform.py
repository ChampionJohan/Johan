#!/usr/bin/env python3
"""유튜브 롱폼(16:9, 1920x1080) 조립: AI 가로 클립(Canva H3 Max, 1344x768) 여러 개 → 제목 카드 + 이름 자막 + 자작 음악 + 엔딩.
사용: python3 -I tools/make_longform.py <clips_dir> <out.mp4>
clips_dir 에 kapi_lf.mp4, coco.mp4 ... 가 있어야 한다. 음악은 tools/short_engine.py 의 Mix(자작, 저작권 없음)."""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
import short_engine as se

W, H = 1920, 1080
FONT = se.FONT
clips = sys.argv[1]
out = sys.argv[2]
work = os.path.join(clips, 'work')
os.makedirs(work, exist_ok=True)
EP = [('kapi_lf', 'Kapi is Born!', 'Episode 0 - The Hero'), ('coco', 'Coco is Born!', "Episode 1 - Kapi's Twin"),
      ('kimmy', 'Kimmy is Born!', 'Episode 2 - The Shy Rice Ball'), ('bana', 'Bana is Born!', 'Episode 3 - The Kind Sister'),
      ('jjinny', 'Jjinny is Born!', 'Episode 4 - The Steamy Buddy'), ('rami', 'Rami is Born!', 'Episode 5 - The Cool Noodle'),
      ('panny', 'Panny is Born!', 'Episode 6 - The Cheer Star')]


def txt(d, xy, s, size, fill, anchor='mm', stroke=8, sf=(30, 42, 90)):
    d.text(xy, s, font=ImageFont.truetype(FONT, size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sf)


def card(path, lines, bg=(255, 244, 214)):
    im = Image.new('RGB', (W, H), bg); d = ImageDraw.Draw(im)
    y = H // 2 - 60 * (len(lines) - 1)
    for s, size, col in lines:
        txt(d, (W // 2, y), s, size, col, stroke=8 if size > 120 else 0); y += size + 30
    im.save(path)


def overlay(path, title, sub):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    txt(d, (W // 2, 150), title, 150, se.YELLOW, stroke=10)
    d.rounded_rectangle([60, H - 150, 60 + 760, H - 60], 45, fill=(30, 42, 90, 230))
    d.text((90 + 0, H - 105), sub, font=ImageFont.truetype(FONT, 50), fill=(255, 255, 255), anchor='lm')
    im.save(path)


def run(*a):
    subprocess.run(a, check=True)


segs = []
card(f'{work}/intro.png', [("Kapi's World Trip", 170, se.RED), ('Meet the Friends', 110, se.NAVY)])
run('ffmpeg', '-y', '-loglevel', 'error', '-loop', '1', '-t', '3', '-i', f'{work}/intro.png', '-f', 'lavfi', '-t', '3',
    '-i', 'anullsrc=r=44100:cl=stereo', '-vf', 'fps=24,format=yuv420p', '-c:v', 'libx264', '-crf', '18', '-c:a', 'aac', '-shortest',
    f'{work}/s_intro.mp4')
segs.append(f'{work}/s_intro.mp4')
for key, title, sub in EP:
    src = f'{clips}/{key}.mp4'
    if not os.path.exists(src):
        continue
    ov = f'{work}/ov_{key}.png'
    overlay(ov, title, sub)
    seg = f'{work}/s_{key}.mp4'
    run('ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-loop', '1', '-i', ov, '-filter_complex',
        f"[0:v]scale={W}:{H}:flags=lanczos,fps=24,setsar=1[v];[v][1:v]overlay=0:0:enable='between(t,0.4,4.2)':shortest=1,format=yuv420p[o];"
        f"[0:a]aresample=44100,aformat=channel_layouts=stereo,volume=0.6[a]", '-map', '[o]', '-map', '[a]', '-c:v', 'libx264',
        '-crf', '18', '-c:a', 'aac', '-t', '15', seg)
    segs.append(seg)
card(f'{work}/end.png', [("Kapi's World Trip", 150, se.RED), ('Friends. World. Stars.', 100, se.NAVY)])
run('ffmpeg', '-y', '-loglevel', 'error', '-loop', '1', '-t', '5', '-i', f'{work}/end.png', '-f', 'lavfi', '-t', '5',
    '-i', 'anullsrc=r=44100:cl=stereo', '-vf', 'fps=24,format=yuv420p', '-c:v', 'libx264', '-crf', '18', '-c:a', 'aac', '-shortest',
    f'{work}/s_end.mp4')
segs.append(f'{work}/s_end.mp4')
with open(f'{work}/list.txt', 'w') as f:
    for s in segs:
        f.write(f"file '{s}'\n")
joined = f'{work}/joined.mp4'
run('ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', f'{work}/list.txt', '-c', 'copy', joined)
dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', joined]))
m = se.Mix(); m.a = np.zeros(int(se.SR * (dur + 1)), np.float32)
m.music(dur=dur, g=0.16, mood='lullaby')
m.save(f'{work}/music.wav')
run('ffmpeg', '-y', '-loglevel', 'error', '-i', joined, '-i', f'{work}/music.wav', '-filter_complex',
    '[1:a]volume=0.9,aformat=channel_layouts=stereo[m];[0:a][m]amix=inputs=2:duration=first:normalize=0[a]', '-map', '0:v', '-map', '[a]',
    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', out)
print('done', out, round(dur, 1), 's')
