#!/usr/bin/env python3
"""Monta o anúncio Ego: cenas (saida/<pasta>.mp4) com transição + narração do Gabriel + efeitos (1 por vez). Sem legenda, sem música."""
import json, subprocess
S = "saida/"; NAR = "ego/narracao-gabriel.mp3"
enc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-r", "30"]
def run(c): print(" ".join(c[:8]), "...", flush=True); subprocess.run(c, check=True)
def dur(f): return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]))
P = json.load(open("ego/cenas/plano.json")); PL = P["cenas"]; FIM = P["fim"]
ins, fc, ant = [], [], "[c0]"
for k, c in enumerate(PL):
    ins += ["-i", f"{S}{c['pasta']}.mp4"]
    fc.append(f"[{k}:v]scale=1080:1920,setsar=1,format=yuv420p,tpad=stop_mode=clone:stop_duration=0.5,trim=0:{c['dur']:.3f},setpts=PTS-STARTPTS,fps=30[c{k}]")
for k, c in enumerate(PL[1:], 1):
    tr, d = (c["transicao"], c["lead"]) if c["transicao"] else ("fade", 0.034)
    if not c["transicao"]:
        fc[k] = fc[k].replace(f"trim=0:{c['dur']:.3f}", f"trim=0:{c['dur']:.3f},tpad=start_mode=clone:start_duration={d}")
    fc.append(f"{ant}[c{k}]xfade=transition={tr}:duration={d}:offset={c['ini'] - d:.3f}[x{k}]"); ant = f"[x{k}]"
run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", ant, "-t", f"{FIM}", *enc, S + "video.mp4"])
print("video:", round(dur(S + "video.mp4"), 2), "s (esperado", FIM, ")")

SFX = [("whoosh1", 0.05, .35), ("impacto", 1.45, .55), ("whoosh2", 2.75, .35), ("notificacao", 5.0, .4), ("whoosh1", 5.75, .3),
       ("impacto", 7.9, .7), ("whoosh2", 8.55, .35), ("clique", 10.38, .45), ("clique", 11.32, .45), ("whoosh1", 12.0, .3),
       ("clique", 12.9, .4), ("clique", 15.45, .35), ("clique", 15.85, .35), ("clique", 16.25, .35), ("clique", 16.65, .35),
       ("explosao1", 17.52, .6), ("whoosh2", 18.75, .35), ("impacto", 20.4, .45), ("clique", 21.55, .4), ("clique", 22.5, .4),
       ("whoosh1", 23.4, .3), ("impacto", 23.95, .55), ("notificacao", 25.85, .3), ("notificacao", 27.6, .3), ("whoosh2", 29.0, .3),
       ("clique", 30.3, .35), ("explosao2", 31.56, .5), ("notificacao", 32.55, .45), ("whoosh1", 33.2, .3), ("notificacao", 35.6, .35),
       ("whoosh2", 36.4, .3), ("impacto", 39.14, .45), ("clique", 40.65, .3), ("impacto", 42.14, .55), ("whoosh1", 42.6, .3),
       ("notificacao", 44.6, .4), ("whoosh2", 45.4, .35), ("clique", 48.3, .35), ("whoosh1", 49.6, .3), ("impacto", 51.0, .6),
       ("whoosh2", 51.75, .35), ("clique", 53.85, .45), ("clique", 55.5, .45)]
last = -9
for _, t, _ in SFX:
    assert t - last >= 0.399, ("efeitos colados", t); last = t
ain = ["-i", NAR] + [x for f, _, _ in SFX for x in ("-i", f"sfx/{f}.mp3")]
lab, fcs = ["[0:a]aresample=48000,aformat=channel_layouts=stereo[nar]"], []
for i, (f, t, v) in enumerate(SFX):
    lab.append(f"[{i + 1}:a]aresample=48000,aformat=channel_layouts=stereo,volume={v},adelay={int(t * 1000)}:all=1[s{i}]"); fcs.append(f"[s{i}]")
mix = ";".join(lab) + ";[nar]" + "".join(fcs) + f"amix=inputs={1 + len(fcs)}:normalize=0:duration=longest,apad,atrim=0:{FIM},loudnorm=I=-14:TP=-1.5:LRA=11[a]"
run(["ffmpeg", "-v", "error", "-y", *ain, "-filter_complex", mix, "-map", "[a]", "-ar", "48000", S + "som.wav"])
run(["ffmpeg", "-v", "error", "-y", "-i", S + "video.mp4", "-i", S + "som.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
     "-c:a", "aac", "-b:a", "192k", "-t", f"{FIM}", S + "anuncio-ego.mp4"])
print("pronto:", round(dur(S + "anuncio-ego.mp4"), 2), "s")
# conferência: folhas de quadros (3 por segundo) e quadros congelados
run(["ffmpeg", "-v", "error", "-y", "-i", S + "anuncio-ego.mp4", "-vf", "fps=3,scale=180:-1,tile=10x3", S + "folha-%02d.jpg"])
r = subprocess.run(["ffmpeg", "-i", S + "anuncio-ego.mp4", "-vf", "freezedetect=n=0.002:d=1.2", "-map", "0:v", "-f", "null", "-"], capture_output=True, text=True).stderr
open(S + "congelados.txt", "w").write("\n".join(l for l in r.splitlines() if "freeze" in l)); print(open(S + "congelados.txt").read())
