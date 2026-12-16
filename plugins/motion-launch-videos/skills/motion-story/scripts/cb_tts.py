# Chatterbox TTS, batch: python -I cb_tts.py jobs.jsonl
# Each job line: {"text", "out", "seed", "lang", "ref", "cfg", "exag", "temp", "model"}. One model load per batch.
# model "mtl" (default): multilingual, 23 languages. Settings that read French best (Adjugé session, Dec 2026):
#   ref fr_f1.flac, cfg 0.3, exag 0.5, temp 0.7.
# model "turbo": Chatterbox Turbo, English only, 1-step decoder (faster), paralinguistic tags ([laugh], [chuckle]).
#   Ignores cfg/exag. Weights from ResembleAI/chatterbox-turbo in HF_HOME.
# ref "" or null = the model's built-in voice (conds.pt).
import glob, json, os, sys, torch, torchaudio as ta

dev = "mps" if torch.backends.mps.is_available() else "cpu"
_load = torch.load
torch.load = lambda *a, **k: _load(*a, **({"map_location": torch.device(dev)} | k))

jobs = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
kind = jobs[0].get("model", "mtl") if jobs else "mtl"
if kind == "turbo":
    from chatterbox.tts_turbo import ChatterboxTurboTTS
    hub = os.path.join(os.environ.get("HF_HOME", os.path.expanduser("~/.cache/huggingface")), "hub")
    snap = sorted(glob.glob(os.path.join(hub, "models--ResembleAI--chatterbox-turbo", "snapshots", "*")))[-1]
    m = ChatterboxTurboTTS.from_local(snap, dev)
else:
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    m = ChatterboxMultilingualTTS.from_pretrained(device=dev)

for j in jobs:
    torch.manual_seed(j.get("seed", 1))
    ref = j.get("ref") or None
    if kind == "turbo":
        w = m.generate(j["text"], audio_prompt_path=ref, temperature=j.get("temp", 0.8))
    else:
        w = m.generate(j["text"], language_id=j.get("lang", "fr"), audio_prompt_path=ref,
                       exaggeration=j.get("exag", 0.5), cfg_weight=j.get("cfg", 0.3), temperature=j.get("temp", 0.7))
    ta.save(j["out"], w, m.sr)
    print("ok", j["out"], flush=True)
