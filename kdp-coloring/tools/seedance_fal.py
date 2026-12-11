#!/usr/bin/env python3
"""Seedance 2.0 (ByteDance) 영상 생성 — fal.ai 큐 API. 기준 그림 여러 장 + 프롬프트 → 15초 영상(음성·립싱크 포함).
키는 네트워크 프록시가 주입한다(request_credential 로 host=queue.fal.run, 헤더 Authorization, 접두어 Key).
  python3 -I tools/seedance_fal.py OUT.mp4 --prompt "..." --ref a.png --ref b.png [--start first.png] [--dur 15] [--res 720p] [--ratio 16:9] [--no-audio]
프롬프트에서 기준 그림은 @Image1, @Image2 … 로 가리킨다(--ref 순서). --start 가 있으면 image-to-video(첫 프레임 고정).
비용(fal 공시): 720p 약 $0.30/초 → 15초 약 $4.5, 1080p 약 $0.68/초."""
import sys, json, time, base64, mimetypes, subprocess, urllib.request, urllib.error
A = sys.argv; opt = lambda k, d=None: A[A.index(k) + 1] if k in A else d
multi = lambda k: [A[i + 1] for i, x in enumerate(A) if x == k]
out = A[1]; prompt = opt("--prompt"); refs = multi("--ref"); start = opt("--start")
if not prompt: sys.exit("--prompt 필요")
def uri(p):
    return f"data:{mimetypes.guess_type(p)[0] or 'image/png'};base64," + base64.b64encode(open(p, "rb").read()).decode()
model = "bytedance/seedance-2.0/" + ("image-to-video" if start else "reference-to-video")
body = {"prompt": prompt, "resolution": opt("--res", "720p"), "duration": str(opt("--dur", "15")),
        "aspect_ratio": opt("--ratio", "16:9"), "generate_audio": "--no-audio" not in A}
if start: body["image_url"] = uri(start)
elif refs: body["image_urls"] = [uri(r) for r in refs]
def call(url, data=None):
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None,
                                 headers={"Content-Type": "application/json", "Authorization": "Key proxy-injected"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=120))
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code}: {e.read()[:500]}")
job = call(f"https://queue.fal.run/{model}", body); print("job", job["request_id"], flush=True)
while True:
    time.sleep(10); s = call(job["status_url"])
    print(s.get("status"), flush=True)
    if s.get("status") == "COMPLETED": break
res = call(job["response_url"]); url = res["video"]["url"]
subprocess.run(["curl", "-sL", url, "-o", out], check=True); print("saved", out, "seed", res.get("seed"))
