#!/usr/bin/env python3
"""라바식 빠른 편집: 클립에서 핵심만 잘라 빠르게(2x) + 중요 순간은 슬로모션, 음악 없이 효과음만.
사용: python3 tools/make_mini_fast.py longform/mini/ep1n OUT.mp4"""
import subprocess, sys, os, wave
import numpy as np
folder, out = sys.argv[1], sys.argv[2]
SR = 44100
rng = np.random.default_rng(3)
# (clip, in, out, speed, [(offset_sec_in_output, sfx), ...])
SEG = [
 (1, 0.0, 1.4, 1.0, [(0.1, "rumble"), (0.9, "rumble")]),
 (1, 3.6, 5.6, 2.0, [(0.0, "whoosh"), (0.2, "train")]),
 (1, 10.0, 12.0, 1.0, [(0.2, "rumble"), (1.1, "rumble"), (1.9, "gulp")]),
 (2, 1.0, 2.8, 1.5, [(0.1, "coin"), (0.35, "coin"), (0.6, "coin"), (0.85, "coin"), (1.1, "coin")]),
 (2, 3.5, 6.0, 2.0, [(0.2, "boing"), (0.6, "boing"), (1.0, "boing")]),
 (2, 8.5, 10.5, 1.0, [(0.1, "hum"), (1.0, "whoosh")]),
 (2, 10.8, 12.2, 0.4, [(0.0, "rattle"), (2.6, "thunk")]),
 (2, 12.5, 14.5, 1.0, [(0.1, "whoosh"), (1.2, "twang")]),
 (3, 0.0, 1.6, 1.0, [(0.2, "tip"), (0.5, "tip"), (0.8, "tip"), (1.3, "whoosh")]),
 (3, 3.5, 7.5, 1.6, [(0.0, "foot"), (0.6, "foot"), (1.2, "foot"), (1.8, "foot")]),
 (3, 7.5, 9.3, 1.0, [(0.1, "twang"), (1.2, "twang"), (1.7, "thud")]),
 (3, 9.8, 11.8, 0.5, [(0.1, "swoosh"), (1.6, "squawk")]),
 (3, 12.0, 14.0, 1.5, [(0.1, "wind")]),
 (4, 0.5, 3.8, 1.5, [(0.0, "steam"), (0.8, "steam"), (1.5, "bump")]),
 (4, 5.0, 6.8, 2.0, [(0.2, "stomp"), (0.6, "stomp")]),
 (4, 9.0, 12.5, 0.7, [(0.0, "hush"), (2.2, "wind")]),
 (5, 0.0, 4.0, 2.0, [(0.0, "whoosh"), (0.5, "foot"), (1.0, "foot"), (1.5, "foot")]),
 (5, 4.0, 8.5, 1.5, [(0.2, "foot"), (0.8, "puff"), (1.6, "boing"), (2.4, "foot")]),
 (5, 10.0, 12.3, 1.0, [(0.5, "tip")]),
 (5, 12.3, 14.3, 0.5, [(2.5, "chime")]),
 (6, 0.0, 4.5, 1.5, [(0.3, "munch"), (0.8, "munch"), (1.5, "munch")]),
 (6, 5.0, 9.0, 1.3, [(0.3, "coo"), (1.6, "chirp"), (2.6, "chirp")]),
 (6, 10.2, 12.2, 1.0, [(0.2, "sparkle"), (1.2, "chime")]),
 (6, 12.5, 14.5, 1.0, [(0.1, "wind"), (1.0, "sparkle")]),
]
def dur(s): return (s[2]-s[1])/s[3]
starts=[]; t=0
for s in SEG: starts.append(t); t+=dur(s)
total=t
print("total", round(total,1))
buf=np.zeros(int((total+1)*SR))
def put(t0, x, amp=1.0):
    i=int(t0*SR); n=min(len(x), len(buf)-i)
    if n>0: buf[i:i+n]+=amp*x[:n]
def tt(d): return np.arange(int(d*SR))/SR
def lp(x,k): return np.convolve(x,np.ones(k)/k,mode="same")
def env(d,a=.02,r=None):
    t=tt(d); r=r or d*.6
    return np.minimum(1,t/a)*np.exp(-t/(r/3))
def bell(f,d,amp=1):
    t=tt(d); return amp*(np.sin(2*np.pi*f*t)+.4*np.sin(2*np.pi*f*2.76*t)*np.exp(-t*8))*np.exp(-t*5)
def sfx(name):
    if name=="rumble":
        d=.9; t=tt(d); x=lp(rng.standard_normal(len(t)),300)*8+np.sin(2*np.pi*(55+25*np.sin(2*np.pi*6*t))*t)
        return .7*x*np.sin(np.pi*t/d)
    if name=="gulp": t=tt(.25); return .5*np.sin(2*np.pi*(300-600*t)*t)*np.exp(-t*12)
    if name=="whoosh":
        d=.5; t=tt(d); x=lp(rng.standard_normal(len(t)),int(60-40*0.5)); return .6*x*np.sin(np.pi*t/d)**2*6
    if name=="train":
        d=1.6; t=tt(d); x=lp(rng.standard_normal(len(t)),40)*4*(1+.5*np.sin(2*np.pi*14*t)); return .4*x*np.sin(np.pi*t/d)
    if name=="coin":
        return .7*bell(2300,.5)+.3*bell(3100,.5)
    if name=="boing":
        d=.35; t=tt(d); return .5*np.sin(2*np.pi*(250+700*t+60*np.sin(2*np.pi*20*t))*t)*np.exp(-t*7)
    if name=="hum":
        d=1.2; t=tt(d); return .25*np.sin(2*np.pi*100*t)*np.sin(np.pi*t/d)
    if name=="rattle":
        d=2.4; t=tt(d); x=rng.standard_normal(len(t))*(np.sin(2*np.pi*30*t)>0); return .25*lp(x,20)*6*np.sin(np.pi*t/d)
    if name=="thunk":
        d=.4; t=tt(d); return 1.0*np.sin(2*np.pi*70*t)*np.exp(-t*14)+.3*lp(rng.standard_normal(len(t)),8)*np.exp(-t*30)
    if name=="twang":
        d=.5; t=tt(d); return .5*np.sin(2*np.pi*(400+300*np.exp(-t*6))*t)*np.exp(-t*6)
    if name=="tip":
        d=.12; t=tt(d); return .5*lp(rng.standard_normal(len(t)),6)*np.exp(-t*40)*6
    if name=="foot":
        d=.15; t=tt(d); return .6*np.sin(2*np.pi*120*t)*np.exp(-t*30)+.25*lp(rng.standard_normal(len(t)),10)*np.exp(-t*40)*5
    if name=="thud":
        d=.3; t=tt(d); return .9*np.sin(2*np.pi*90*t)*np.exp(-t*16)
    if name=="swoosh":
        d=1.4; t=tt(d); x=lp(rng.standard_normal(len(t)),30)*5; return .5*x*np.sin(np.pi*t/d)**2
    if name=="squawk":
        d=.4; t=tt(d); f=900-500*t; x=np.sign(np.sin(2*np.pi*np.cumsum(f)/SR)); return .3*lp(x,6)*np.exp(-t*5)
    if name=="wind":
        d=1.4; t=tt(d); x=lp(rng.standard_normal(len(t)),80)*10; return .3*x*np.sin(np.pi*t/d)
    if name=="steam":
        d=.7; t=tt(d); x=rng.standard_normal(len(t)); x=x-lp(x,4); return .18*x*np.sin(np.pi*t/d)
    if name=="bump":
        d=.25; t=tt(d); return .8*np.sin(2*np.pi*130*t)*np.exp(-t*20)
    if name=="stomp":
        d=.25; t=tt(d); return .9*np.sin(2*np.pi*80*t)*np.exp(-t*18)
    if name=="hush":
        d=.6; t=tt(d); return .0*t
    if name=="puff":
        d=.4; t=tt(d); x=rng.standard_normal(len(t)); x=x-lp(x,4); return .2*x*np.exp(-t*6)
    if name=="chime":
        out=np.zeros(int(2.0*SR))
        for k,f in enumerate((1047,1319,1568,2093)):
            b=bell(f,1.6,.35); i=int(k*.12*SR); out[i:i+len(b)]+=b[:len(out)-i]
        return out
    if name=="munch":
        d=.18; t=tt(d); return .4*lp(rng.standard_normal(len(t)),12)*np.exp(-t*25)*8
    if name=="coo":
        d=.6; t=tt(d); return .25*np.sin(2*np.pi*(360+40*np.sin(2*np.pi*5*t))*t)*np.sin(np.pi*t/d)
    if name=="chirp":
        d=.25; t=tt(d); return .25*np.sin(2*np.pi*(1700+900*t)*t)*np.sin(np.pi*t/d)
    if name=="sparkle":
        out=np.zeros(int(1.2*SR))
        for k in range(6):
            b=bell(2200+k*350,.5,.15); i=int(k*.1*SR); out[i:i+len(b)]+=b[:len(out)-i]
        return out
    return np.zeros(10)
for s,st in zip(SEG,starts):
    for off,nm in s[4]: put(st+off, sfx(nm))
# subtle room tone
buf+=.004*lp(rng.standard_normal(len(buf)),20)
buf=buf/np.max(np.abs(buf))*.8
wavp=os.path.join(os.path.dirname(os.path.abspath(out)) or ".","mini_sfx.wav")
with wave.open(wavp,"w") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((buf*32767).astype("<i2").tobytes())
# video
inp=[]
for c in sorted(set(s[0] for s in SEG)): inp+=["-i",f"{folder}/c0{c}.mp4"]
idx={c:i for i,c in enumerate(sorted(set(s[0] for s in SEG)))}
fc=[]
for k,s in enumerate(SEG):
    c,a,b,sp=s[:4]
    f=f"[{idx[c]}:v]trim={a}:{b},setpts=(PTS-STARTPTS)/{sp}"
    if sp<1: f+=",minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:vsbmc=1"
    else: f+=",fps=24"
    f+=",scale=1920:1080:flags=lanczos,setsar=1[v%d]"%k
    fc.append(f)
fc.append("".join(f"[v{k}]" for k in range(len(SEG)))+f"concat=n={len(SEG)}:v=1:a=0[vout]")
subprocess.check_call(["ffmpeg","-v","error","-y",*inp,"-i",wavp,"-filter_complex",";".join(fc),"-map","[vout]","-map",f"{len(idx)}:a","-t",f"{total:.2f}","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k",out])
print("ok",round(total,1))
