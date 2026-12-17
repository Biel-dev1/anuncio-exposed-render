"""Transcreve um vídeo com o tempo de cada palavra -> saida/<nome>.json (+ trechos de silêncio)."""
import json, subprocess, sys, re
from faster_whisper import WhisperModel
f = sys.argv[1]; nome = f.split("/")[-1].rsplit(".", 1)[0]
m = WhisperModel("medium", device="cpu", compute_type="int8")
import numpy as np
pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
segs, _ = m.transcribe(np.frombuffer(pcm, np.float32), language="pt", word_timestamps=True, vad_filter=False)
pal = [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)} for s in segs for w in s.words]
r = subprocess.run(["ffmpeg", "-i", f, "-af", "silencedetect=n=-40dB:d=0.3", "-f", "null", "-"], capture_output=True, text=True).stderr
sil = re.findall(r"silence_(start|end): ([\d.]+)", r)
json.dump({"arquivo": f, "palavras": pal, "silencio": sil}, open(f"saida/{nome}.json", "w"), ensure_ascii=False, indent=1)
print(" ".join(f"{p['w']}[{p['s']}]" for p in pal)); print(sil)
