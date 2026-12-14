#!/usr/bin/env python3
"""EP1 조립: 오프닝 + 본편 클립(순서 고정) + 엔딩곡(클립 일부 몽타주 위).
  python3 -I tools/assemble_ep1.py [--out NAME]   (자막은 별도 단계)"""
import subprocess, os, sys
D = "longform/mini/ep1v3"
order = ["01","03","04","05","06","07","08","09","10","11","12","13","14","15","16","17","18","19","20",
         "21","22","23","24","25","26","27","28","29","30","33","31","31b","32","34","35","36a","36b","36c",
         "37","38","38b","39"]
files = [f"{D}/FINAL_OPENING.mp4"] + [f"{D}/c{n}.mp4" for n in order]
for f in files: assert os.path.exists(f), f
# 엔딩 몽타주: (클립, 시작초) 6컷 x ~5.7초
ending = [("37",0.2),("39",3.2),("34",3.0),("35",6.0),("39",9.2),("39",12.2)]
END_AUDIO = "music/theme/FINAL_ending.mp3"
inputs = sum([["-i", f] for f in files], [])
fc = "".join(f"[{i}:v]scale=1920:1080:flags=lanczos,setsar=1,fps=24[v{i}];[{i}:a]aresample=44100,aformat=channel_layouts=stereo[a{i}];" for i in range(len(files)))
fc += "".join(f"[v{i}][a{i}]" for i in range(len(files))) + f"concat=n={len(files)}:v=1:a=1[vm][am]"
out = f"{D}/EP1_body.mp4"
subprocess.run(["ffmpeg","-y","-loglevel","error",*inputs,"-filter_complex",fc,"-map","[vm]","-map","[am]","-c:v","libx264","-pix_fmt","yuv420p","-crf","18","-c:a","aac","-b:a","160k",out],check=True)
# ending
ein = []; efc = ""
seg = 34.032/len(ending)
for i,(n,s) in enumerate(ending):
    ein += ["-ss",str(s),"-t",f"{seg:.3f}","-i",f"{D}/c{n}.mp4"]
    efc += f"[{i}:v]scale=1920:1080:flags=lanczos,setsar=1,fps=24[e{i}];"
efc += "".join(f"[e{i}]" for i in range(len(ending))) + f"concat=n={len(ending)}:v=1:a=0,fade=t=in:d=1,fade=t=out:st=32.5:d=1.5[ev]"
ein += ["-i", END_AUDIO]
subprocess.run(["ffmpeg","-y","-loglevel","error",*ein,"-filter_complex",efc,"-map","[ev]","-map",f"{len(ending)}:a","-t","34.032","-c:v","libx264","-pix_fmt","yuv420p","-crf","18","-c:a","aac","-b:a","160k",f"{D}/EP1_ending.mp4"],check=True)
open(f"{D}/_list.txt","w").write(f"file 'EP1_body.mp4'\nfile 'EP1_ending.mp4'\n")
final = f"{D}/EP1_nosub.mp4"
subprocess.run(["ffmpeg","-y","-loglevel","error","-i",out,"-i",f"{D}/EP1_ending.mp4","-filter_complex","[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]","-map","[v]","-map","[a]","-c:v","libx264","-pix_fmt","yuv420p","-crf","20","-c:a","aac","-b:a","160k",final],check=True)
print(final)
