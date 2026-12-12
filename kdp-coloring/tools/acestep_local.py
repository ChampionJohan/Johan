# 로컬 CPU 에서 ACE-Step 1.5 (MIT) 로 노래 생성: venv(py3.12)+torch, 체크포인트 /tmp/ace/ckpt (ACE-Music/Ace-Step1.5: acestep-v15-turbo, vae, Qwen3-Embedding-0.6B). 150초 곡 약 6.5분.
# 사용: python gen.py caption.txt lyrics.txt 150 OUTDIR  (VAE 디코드는 메모리 때문에 chunk 96/overlap 16 으로 패치)
import sys, time, os
sys.path.insert(0, "/tmp/ace/ACE-Step-1.5")
from acestep.handler import AceStepHandler
from acestep.llm_inference import LLMHandler
from acestep.inference import GenerationParams, GenerationConfig, generate_music
cap = open(sys.argv[1]).read().strip(); lyr = open(sys.argv[2]).read().strip(); dur = float(sys.argv[3]); out = sys.argv[4]
d = AceStepHandler(); l = LLMHandler()
print(d.initialize_service(project_root="/tmp/ace/ACE-Step-1.5", config_path="acestep-v15-turbo", device="cpu"), flush=True)
_o=d.tiled_decode
d.tiled_decode=lambda lat, **k: _o(lat, chunk_size=96, overlap=16, offload_wav_to_cpu=True)
p = GenerationParams(caption=cap, lyrics=lyr, bpm=124, duration=dur, vocal_language="en", inference_steps=8, thinking=False)
t = time.time()
r = generate_music(d, l, p, GenerationConfig(batch_size=1, audio_format="mp3"), save_dir=out)
print("success", r.success, r.error, time.time() - t, [a["path"] for a in r.audios] if r.success else "")
