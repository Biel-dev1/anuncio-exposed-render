#!/usr/bin/env python3
"""Monta o anúncio inteiro: gancho (pronto) + parte narrada (cenas HyperFrames + exposeds no quadrado + narração + efeitos)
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

# linha do tempo da parte narrada: (início, fim, tipo, dado)
SEG = [(0.0, 4.3, "preto", None),
       (4.3, 6.9, "clip", (OBS, 10.48)),           # "o cara tá de hack, você chama o ADM"
       (6.9, 8.74, "clip", (SHE, 71.64)),          # "...e o ADM some" — "eles tão fechando (o ticket)"
       (8.74, 14.2, "clip", (OBS, 13.08)),         # "o hackudo é amigo do ADM... limpo" — "liberou o cara numa boa"
       (14.2, 16.9, "clip", (SHE, 21.62)),         # "some com o seu dinheiro" — "não me reembolsou meu dinheiro"
       (16.9, 22.8, "cena", "discord"),
       (22.8, 26.2, "preto", None),                # "Agora... e se eu te contar"
       (26.2, 32.5, "cena", "riscos"),
       (32.5, 35.6, "cena", "existe"),
       (35.6, 39.4, "cena", "lembra"),
       (39.4, 45.6, "cena", "s3"),
       (45.6, 52.48, "cena", "cadeado"),
       (52.48, 59.16, "cena", "vitoria"),
       (59.16, FIM_N, "cena", "fim")]
LADO = 864                                          # quadrado dos exposeds (= tamanho final do gancho, 80%)
partes, clipaud = [], []
for k, (a, b, tipo, d) in enumerate(SEG):
    o = f"{S}n{k:02d}.mp4"; D = b - a
    if tipo == "preto":
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=black:s=1080x1920:r=30:d={D:.3f}", *enc, o])
    elif tipo == "clip":
        f, ini = d
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ini}", "-t", f"{D:.3f}", "-i", f, "-filter_complex",
             f"color=0x070604:s=1080x1920:r=30:d={D:.3f}[bg];[0:v]crop='min(iw,ih)':'min(iw,ih)',scale={LADO}:{LADO},setsar=1,fps=30[q];"
             f"[bg][q]overlay=(W-w)/2:(H-h)/2:shortest=1[v]", "-map", "[v]", "-t", f"{D:.3f}", *enc, o])
        clipaud.append((f, ini, D, a))
    else:
        c = f"{S}cena-{d}.mp4"
        run(["ffmpeg", "-v", "error", "-y", "-i", c, "-vf", "fps=30,scale=1080:1920,setsar=1,tpad=stop_mode=clone:stop_duration=1",
             "-t", f"{D:.3f}", *enc, o])
    partes.append(o)
ins = [x for p in partes for x in ("-i", p)]
run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", "".join(f"[{i}:v]" for i in range(len(partes))) + f"concat=n={len(partes)}:v=1:a=0[v]",
     "-map", "[v]", *enc, S + "narrada.mp4"])

# som da parte narrada: voz + efeitos (1 por vez) + fala dos exposeds bem baixinha por baixo
SFX = [("whoosh2", 16.9, .45), ("notificacao", 20.6, .5), ("impacto", 22.88, .8),
       ("clique", 27.83, .6), ("clique", 28.79, .6), ("clique", 29.89, .6), ("clique", 31.21, .6),
       ("impacto", 33.2, .7), ("whoosh1", 36.8, .5), ("explosao2", 38.8, .6), ("impacto", 40.13, .7),
       ("clique", 46.05, .5), ("clique", 47.2, .5), ("explosao1", 53.3, .7), ("notificacao", 55.14, .6), ("impacto", 59.16, .8)]
last = -9
for _, t, _ in SFX:
    assert t - last >= 0.4, ("efeitos colados", t); last = t
ain = ["-i", NAR] + [x for f, _, _ in SFX for x in ("-i", f"sfx/{f}.mp3")] + [x for f, ini, D, _ in clipaud for x in ("-ss", f"{ini}", "-t", f"{D:.3f}", "-i", f)]
fc, lab = [], ["[0:a]aresample=48000,aformat=channel_layouts=stereo,volume=1.0[nar]"], ["[nar]"]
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
run(["python3", "legendas.py", S + "narrada.mp4", S + "words.json", S + "narrada.wav", S + "narrada-leg.mp4", "0", "1430"])

# junta gancho + parte narrada
G = A + "gancho-1080.mp4"
run(["ffmpeg", "-v", "error", "-y", "-i", G, "-i", S + "narrada-leg.mp4", "-filter_complex",
     "[0:v]fps=30,setsar=1[v0];[0:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-1.5:LRA=11[a0];"
     "[1:v]fps=30,setsar=1[v1];[1:a]aresample=48000,aformat=channel_layouts=stereo[a1];"
     "[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]", "-map", "[v]", "-map", "[a]", *enc, "-c:a", "aac", "-b:a", "192k", S + "anuncio-exposed.mp4"])
print("pronto:", S + "anuncio-exposed.mp4", round(dur(S + "anuncio-exposed.mp4"), 2), "s")
