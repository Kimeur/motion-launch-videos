# Qwen3-TTS VoiceDesign, batch: python -I qwen_tts.py jobs.jsonl
# Each job line: {"text", "out", "seed", "lang", "instruct"}. One model load per batch.
# instruct = the voice description plus the emotion of the line, in plain words (any language; the line's own reads best).
# Model Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign from HF_HOME (the load asks the Hugging Face API, so no offline mode).
# Languages: zh en ja ko de fr ru pt es it. On Apple Silicon: mps, float32, about 6 s of compute per second of audio.
# Limits (one run at a time on the machine, free memory and disk checked, GPU memory capped, a watchdog and a
# timeout): guard.py beside the weights (HF_HOME/../guard.py, i.e. ~/.venvs/qwen-tts/guard.py), loaded when it is
# there and entered BEFORE torch is imported. A run takes about 11.5 GB on Apple Silicon; exit code 75 = refused or
# stopped by a limit, try again later.
import importlib.util, json, os, sys

jobs = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8") if l.strip()]
guard = None
# only from an absolute HF_HOME: never a guard.py that happens to sit in the current folder
_hf = os.environ.get("HF_HOME", "").rstrip("/")
_g = os.path.join(os.path.dirname(_hf), "guard.py") if os.path.isabs(_hf) else "(HF_HOME is not an absolute path)"
if os.path.isabs(_g) and os.path.isfile(_g):
    _spec = importlib.util.spec_from_file_location("qwen_guard", _g)
    guard = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(guard)
    guard.enter([j["text"] for j in jobs])
else:
    print(f"qwen: no guard.py at {_g}: running without machine limits", flush=True)   # stdout: voice.mjs shows it live

import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

LANG = {"zh": "Chinese", "en": "English", "ja": "Japanese", "ko": "Korean", "de": "German", "fr": "French",
        "ru": "Russian", "pt": "Portuguese", "es": "Spanish", "it": "Italian"}

bad = sorted({j.get("lang", "fr") for j in jobs} - set(LANG))
if bad:
    sys.exit(f"qwen: language not supported: {', '.join(bad)} (one of {' '.join(LANG)})")
dev = "cuda:0" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", device_map=dev,
                                  dtype=torch.bfloat16 if dev.startswith("cuda") else torch.float32)

for j in jobs:
    torch.manual_seed(j.get("seed", 1))
    wavs, sr = m.generate_voice_design(text=j["text"], language=LANG[j.get("lang", "fr")], instruct=j["instruct"])
    sf.write(j["out"], np.asarray(wavs[0], dtype=np.float32), sr)
    print("ok", j["out"], flush=True)
    if guard:
        guard.after_item()
