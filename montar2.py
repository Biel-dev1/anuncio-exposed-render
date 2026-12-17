#!/usr/bin/env python3
"""v2 — Monta o anúncio inteiro: gancho (pronto) + parte narrada (cenas HyperFrames + exposeds no quadrado + narração + efeitos)
e queima a legenda (legendas.py) só na parte narrada. Roda no GitHub depois que as cenas foram renderizadas.
Uso: python3 montar.py   (espera saida/cena-<nome>.mp4 de cada cena)"""
import json, os, subprocess
A = "anexos/"; S = "saida/"
enc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-r", "30"]
def run(c): print(" ".join(c[:8]), "...", flush=True); subprocess.run(c, check=True)
def dur(f): return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]))
OBS = A + "org_obscuro_2026-12-16-22-52-30_1797472350291.mp4"
SHE = A + "shelbygmbr_2026-12-16-22-51-30_1797472290434.mp4"
NAR = A + "narracao-gabriel.mp3"
FIM_N = 64.9                                        # fim da parte narrada (narração tem 64.16 s)

# v2: cenas renderizadas (saida/<pasta>.mp4) ligadas com transição (xfade só no vídeo), tempos do plano
PL = json.load(open("cenas2/plano.json"))["cenas"]
ins, fc, ant = [], [], "[c0]"
for k, c in enumerate(PL):
    ins += ["-i", f"{S}{c['pasta']}.mp4"]
    fc.append(f"[{k}:v]fps=30,scale=1080:1920,setsar=1,format=yuv420p,settb=AVTB,tpad=stop_mode=clone:stop_duration=0.5,trim=0:{c['dur']:.3f},setpts=PTS-STARTPTS[c{k}]")
for k, c in enumerate(PL[1:], 1):
    tr, d = (c["transicao"], c["lead"]) if c["transicao"] else ("fade", 0.034)
    off = c["ini"] - d
    if not c["transicao"]:   # corte seco: a cena não tem sobra no começo, então começa 1 quadro depois
        fc[k] = fc[k].replace(f"trim=0:{c['dur']:.3f}", f"trim=0:{c['dur']:.3f},tpad=start_mode=clone:start_duration={d}")
    fc.append(f"{ant}[c{k}]xfade=transition={tr}:duration={d}:offset={off:.3f}[x{k}]"); ant = f"[x{k}]"
run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", ant, "-t", f"{FIM_N}", *enc, S + "narrada.mp4"])
print("narrada:", round(dur(S + "narrada.mp4"), 2), "s (esperado", FIM_N, ")")
clipaud = [((OBS if c["nome"] in ("hack", "limpo") else SHE), {"hack": 10.48, "some": 71.64, "limpo": 13.08, "dinheiro": 21.62}[c["nome"]],
            c["fim"] - c["ini"], c["ini"]) for c in PL if c["nome"] in ("hack", "some", "limpo", "dinheiro")]

# som da parte narrada: voz + efeitos (1 por vez) + fala dos exposeds bem baixinha por baixo
SFX = [("whoosh1", 4.3, .35), ("impacto", 5.26, .5), ("clique", 6.58, .5), ("clique", 8.08, .45), ("impacto", 13.18, .7),
       ("whoosh2", 16.75, .45), ("notificacao", 17.7, .4), ("notificacao", 19.3, .4), ("impacto", 21.0, .7),
       ("whoosh1", 23.2, .4), ("impacto", 25.6, .8), ("clique", 27.8, .6), ("clique", 28.76, .6), ("clique", 29.86, .6),
       ("clique", 31.18, .6), ("impacto", 32.52, .7), ("notificacao", 33.5, .45), ("whoosh1", 36.8, .5), ("explosao2", 38.95, .6),
       ("impacto", 41.12, .8), ("clique", 44.5, .5), ("clique", 46.0, .5), ("impacto", 48.3, .45), ("impacto", 50.7, .45),
       ("impacto", 51.6, .45), ("explosao1", 54.1, .7), ("notificacao", 55.0, .6), ("impacto", 59.16, .8), ("clique", 63.3, .6)]
last = -9
for _, t, _ in SFX:
    assert t - last >= 0.4, ("efeitos colados", t); last = t
ain = ["-i", NAR] + [x for f, _, _ in SFX for x in ("-i", f"sfx/{f}.mp3")] + [x for f, ini, D, _ in clipaud for x in ("-ss", f"{ini}", "-t", f"{D:.3f}", "-i", f)]
fc, lab = [], ["[0:a]aresample=48000,aformat=channel_layouts=stereo,volume=1.0[nar]"]
for i, (f, t, v) in enumerate(SFX):
    lab.append(f"[{i + 1}:a]aresample=48000,aformat=channel_layouts=stereo,volume={v},adelay={int(t * 1000)}:all=1[s{i}]"); fc.append(f"[s{i}]")
base = 1 + len(SFX)
for j, (_, _, D, t) in enumerate(clipaud):
    lab.append(f"[{base + j}:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.14,afade=t=in:d=0.15,afade=t=out:st={D - 0.2:.3f}:d=0.2,adelay={int(t * 1000)}:all=1[c{j}]"); fc.append(f"[c{j}]")
mix = ";".join(lab) + ";" + "[nar]" + "".join(fc) + f"amix=inputs={1 + len(fc)}:normalize=0:duration=longest,apad,atrim=0:{FIM_N}[a]"
run(["ffmpeg", "-v", "error", "-y", *ain, "-filter_complex", mix, "-map", "[a]", "-ar", "48000", S + "narrada.wav"])

# legenda só da parte narrada (palavras do Whisper, com correções)
P = json.load(open(A + "narracao-palavras.json"))
FIX = {"Rakudo": "hackudo", "18.": "18."}
W = [[FIX.get(p["w"], p["w"]), p["s"], p["e"]] for p in P if p["w"] not in ("Ah,",)]
json.dump(W, open(S + "words.json", "w"), ensure_ascii=False)
CHAVE = {"hack,", "ADM", "some.", "limpo.", "dinheiro.", "tela", "X1", "x1", "mira,", "sense,", "time", "duo", "existe.", "Campo", "Minado?",
         "duelo", "minas.", "servidor.", "dobro,", "cabeça", "moral.", "18."}
os.environ["DESTAQUE"] = ",".join(str(i) for i, w in enumerate(W) if w[0] in CHAVE)
run(["python3", "legendas.py", S + "narrada.mp4", S + "words.json", S + "narrada.wav", S + "narrada-leg.mp4", "0", "1490"])

# junta gancho + parte narrada
G = A + "gancho-1080.mp4"
run(["ffmpeg", "-v", "error", "-y", "-i", G, "-i", S + "narrada-leg.mp4", "-filter_complex",
     "[0:v]fps=30,setsar=1[v0];[0:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-1.5:LRA=11[a0];"
     "[1:v]fps=30,setsar=1[v1];[1:a]aresample=48000,aformat=channel_layouts=stereo[a1];"
     "[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]", "-map", "[v]", "-map", "[a]", *enc, "-c:a", "aac", "-b:a", "192k", S + "anuncio-exposed.mp4"])
print("pronto:", S + "anuncio-exposed.mp4", round(dur(S + "anuncio-exposed.mp4"), 2), "s")
