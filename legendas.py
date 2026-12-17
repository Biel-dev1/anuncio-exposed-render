# Etapa SEPARADA de legenda + som (nunca renderizar legenda junto do 3D).
# Pega o vídeo 3D limpo, queima a legenda (ASS, palavras aparecendo suaves) e junta o mix.wav, com volume de rede social.
# Uso: python3 scripts/legendas.py <video_limpo.mp4> <words.json> <mix.wav> <saida.mp4> [deslocamento_s=0] [topo_px=1400]
import json, subprocess, sys, os, re

video, words_p, mix, saida = sys.argv[1:5]
desl = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0
topo = int(sys.argv[6]) if len(sys.argv) > 6 else 1400
W = [[w, a + desl, b + desl, i] for i, (w, a, b) in enumerate(json.load(open(words_p)))]
# DESTAQUE="3,4,9": índices (no words.json) das palavras-chave que ficam em amarelo
DEST = {int(x) for x in os.environ.get("DESTAQUE", "").split(",") if x.strip()}

# grupos de até 4 palavras; quebra na pontuação
grupos, cur = [], []
for i, w in enumerate(W):
    cur.append(w)
    if re.search(r"[.,:!?…]$", w[0]) or len(cur) >= 4 or i == len(W) - 1:
        grupos.append(cur); cur = []

def ts(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

linhas = []
for i, g in enumerate(grupos):
    a = g[0][1] - 0.08
    b = grupos[i + 1][0][1] - 0.08 if i < len(grupos) - 1 else g[-1][2] + 0.6
    partes = []
    for w, wa, wb, wi in g:
        t0 = int((wa - 0.06 - a) * 1000); t1 = t0 + 220
        cor = "\\c&H3CC8F5&" if wi in DEST else ""
        partes.append(f"{{\\alpha&HE0&{cor}\\t({max(0, t0)},{max(1, t1)},\\alpha&H00&)}}{w}")
    linhas.append(f"Dialogue: 0,{ts(a)},{ts(b)},Leg,,0,0,0,,{{\\an8\\pos(540,{topo})}}" + " ".join(partes))

ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Leg,DejaVu Sans,76,&H00FFFFFF,&H00FFFFFF,&H00180C0A,&H64000000,-1,0,0,0,100,100,0,0,1,5,2,8,70,70,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(linhas) + "\n"
ass_p = os.path.splitext(saida)[0] + ".ass"
open(ass_p, "w").write(ass)
cmd = ["ffmpeg", "-y", "-v", "error", "-i", video, "-i", mix, "-map", "0:v:0", "-map", "1:a:0",
       "-vf", f"ass={ass_p}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
       "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-shortest", saida]
subprocess.run(cmd, check=True)
print("ok:", saida, len(grupos), "legendas")
