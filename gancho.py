#!/usr/bin/env python3
"""Gancho do anúncio: exposeds num quadro que cresce no centro + call em 1.3x no tamanho máximo.
Uso: python3 gancho.py [largura_saida]   (padrão 1080; prévia rápida: 720)"""
import subprocess, sys, os
A = os.environ.get("ANEXOS", "/root/editor-video/pedidos/20261217-015903-953/anexos/")
OUT = os.environ.get("SAIDA", "/root/editor-video/anuncio-exposed/")
W = int(sys.argv[1]) if len(sys.argv) > 1 else 1080
MODO = sys.argv[2:]          # vários PCs: "parte K" | "call I N" | "juntar N"  (vazio = faz tudo aqui)
H = W * 16 // 9
S = 1080                      # lado do quadrado intermediário
START, MAX = 0.42, 0.80       # tamanho do quadro: começa em 25% da largura, para em 80%
# (arquivo, início, fim, [trechos com bipe, relativos ao início do arquivo])
CLIPS = [   # igual à v3 (usuário preferiu a v3 aos cortes secos)
    ("dapazz027_2026-12-16-22-51-45_1797472305823.mp4", 0.00, 3.48, [(1.97, 2.77)]),
    ("org.hydra000_2026-12-16-22-52-01_1797472321519.mp4", 0.07, 1.60, [(1.05, 1.52)]),
    ("orgwolze__2026-12-16-22-52-15_1797472335007.mp4", 0.00, 5.00, [(1.62, 2.02), (3.50, 3.84)]),
    ("org_obscuro_2026-12-16-22-52-30_1797472350291.mp4", 0.36, 2.05, [(1.44, 2.00)]),
    ("shelbygmbr_2026-12-16-22-51-30_1797472290434.mp4", 0.00, 4.30, []),
]
CALL = "Screen_Recording_20261216_225811_YouTube.mp4"
CALL_X, VEL = 230, 1.3
CALL_FIM = 31.05
CALL_INI = 21.20 - 1.2 * VEL     # começa antes: durante o fade de imagem a fala "Aí na segunda" ainda não entrou   # trecho da call: "aí na segunda o cara não dá um capa" ... "foi a única roubada"

def run(cmd):
    print(" ".join(cmd[:6]), "...", flush=True)
    subprocess.run(cmd, check=True)

enc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2"]
partes = []
def dur(f): return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]))
for i, (f, a, b, bipes) in enumerate(CLIPS):
    d = b - a
    vf = f"crop='min(iw,ih)':'min(iw,ih)',scale={S}:{S},setsar=1,fps=30"
    mute = "+".join(f"between(t,{s - a:.2f},{e - a:.2f})" for s, e in bipes) or "0"
    af = (f"[0:a]aresample=48000,aformat=channel_layouts=stereo,volume='if({mute},0,1)':eval=frame[v];"
          f"sine=f=1000:sample_rate=48000:d={d:.2f},aformat=channel_layouts=stereo,volume='if({mute},0.30,0)':eval=frame[b];"
          f"[v][b]amix=inputs=2:normalize=0:duration=first[aout]")
    o = f"{OUT}p{i}.mp4"
    partes.append(o)
    if os.path.exists(o) or (MODO and MODO[:2] != ["parte", str(i)]): continue
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a}", "-t", f"{d}", "-i", A + f, "-filter_complex", f"[0:v]{vf}[vout];{af}",
         "-map", "[vout]", "-map", "[aout]", *enc, o])

# call: recorte quadrado (canais + jogo), nome do servidor borrado, 1.3x, inteira
FADE = 1.2
TILES = 7                      # participantes da call na lista do Discord
lay = f"color=0x111214:s={S}x{S}:r=30[bg];[0:v]setsar=1,split={TILES + 1}[g]" + "".join(f"[t{k}]" for k in range(TILES)) + ";"
lay += "[g]crop=1480:640:582:222,scale=1080:-2[jogo];"
for k in range(TILES):
    lay += f"[t{k}]crop=120:32:314:{299 + 32 * k},scale=240:64[i{k}];"
ant = "bg"
for k in range(TILES):
    x = (60 + 240 * k) if k < 4 else (180 + 240 * (k - 4))
    y = 221 if k < 4 else 297
    lay += f"[{ant}][i{k}]overlay={x}:{y}:shortest=1[l{k}];"; ant = f"l{k}"
lay += f"[{ant}][jogo]overlay=0:391[m];[m]setpts=PTS/{VEL},fps=30[vout];"
vf = lay + f"[0:a]atempo={VEL},aresample=48000,aformat=channel_layouts=stereo[aout]"
o = f"{OUT}pcall.mp4"
if not MODO:
    CF = CALL_FIM or dur(A + CALL)
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{CALL_INI}", "-t", f"{CF - CALL_INI:.3f}", "-i", A + CALL, "-filter_complex", vf,
         "-map", "[vout]", "-map", "[aout]", "-t", f"{(CF - CALL_INI) / VEL:.3f}", *enc, o])
elif MODO[0] == "call":                       # um pedaço da call neste PC
    i, n = int(MODO[1]), int(MODO[2]); D = (CALL_FIM or dur(A + CALL)) - CALL_INI; a = CALL_INI + D * i / n
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-t", f"{D / n:.3f}", "-i", A + CALL, "-filter_complex", vf,
         "-map", "[vout]", "-map", "[aout]", "-t", f"{D / n / VEL:.3f}", *enc, f"{OUT}pcall-{i:02d}.mp4"])
elif MODO[0] == "juntar":                     # junta os pedaços da call
    n = int(MODO[1])
    with open(OUT + "lcall.txt", "w") as fh:
        fh.writelines(f"file '{OUT}pcall-{k:02d}.mp4'\n" for k in range(n))
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", OUT + "lcall.txt", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", o])
if MODO and MODO[0] != "juntar": sys.exit(0)
partes.append(o)

# junta os exposeds recodificando (o concat com -c copy no ffmpeg velho do GitHub cortava o som)
ex = partes[:-1]
ins = [x for f in ex for x in ("-i", f)]
fc = "".join(f"[{k}:v][{k}:a]" for k in range(len(ex))) + f"concat=n={len(ex)}:v=1:a=1[vout][aout]"
run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", fc, "-map", "[vout]", "-map", "[aout]", *enc, OUT + "exposeds.mp4"])
TE = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", OUT + "exposeds.mp4"]))
# fade lento: a call aparece por cima (transparência) — xfade/acrossfade cortavam imagem e som
TC, O = dur(partes[-1]), TE - FADE
run(["ffmpeg", "-v", "error", "-y", "-i", OUT + "exposeds.mp4", "-i", partes[-1], "-filter_complex",
     f"[0:v]tpad=stop_mode=clone:stop_duration={TC:.3f}[a];"
     f"[1:v]format=yuva420p,fade=t=in:st=0:d={FADE}:alpha=1,setpts=PTS+{O:.3f}/TB[b];"
     f"[a][b]overlay=eof_action=pass,format=yuv420p[vout];"
     f"[0:a]afade=t=out:st={TE - 0.25:.3f}:d=0.25,apad[x];[1:a]volume='if(lt(t,{FADE - 0.25}),0,1)':eval=frame,afade=t=in:st={FADE - 0.25}:d=0.25,adelay={int(O * 1000)}:all=1[y];"
     f"[y][x]amix=inputs=2:normalize=0:duration=first[aout]",   # apad: ffmpeg velho do GitHub deixava buraco
     "-map", "[vout]", "-map", "[aout]", "-t", f"{O + TC:.3f}", *enc, OUT + "dentro.mp4"])
T = TE    # o quadro cresce durante os exposeds e para quando a call entra
lado = f"trunc(({START}+({MAX}-{START})*min(1,t/{T:.2f}))*{W}/2)*2"
# final dramático (estilo do vídeo de referência do Green): reverb longo no último "viado", jogo corta seco,
# imagem congela em preto e branco enquanto o eco morre
PAL0, PAL1, CAUDA = 30.60, 30.92, 2.0           # "viado" na gravação da call (s)
TV0, TV1 = O + (PAL0 - CALL_INI) / VEL, O + (PAL1 - CALL_INI) / VEL
TF = O + (29.50 - CALL_INI) / VEL                # congela no último quadro de jogo (29,6 s em diante é a vinheta do FF)
ECO = ("aecho=1:1:37|61|89|113|149|181|223|271|331|401|487|593|719|877|1050|1250|1480|1750:"
       "0.62|0.58|0.55|0.5|0.46|0.42|0.38|0.33|0.29|0.25|0.21|0.18|0.15|0.12|0.09|0.065|0.045|0.03")
fc = (f"color=black:s={W}x{H}:r=30[bg];"
      f"[0:v]trim=end={TF:.3f},setpts=PTS-STARTPTS,fps=30[v1];[1:v]fps=30,format=yuv420p,setsar=1[v2];[v1][v2]concat=n=2:v=1:a=0,"
      f"hue=s='if(gte(t,{TV1:.3f}),0,1)',scale=w='{lado}':h='{lado}':eval=frame[q];"
      f"[bg][q]overlay=x='(W-w)/2':y='(H-h)/2':shortest=1:eval=frame[vout];"
      f"[0:a]asplit[a][b];[a]atrim=0:{TV1:.3f},afade=t=out:st={TV1 - 0.04:.3f}:d=0.04,apad=pad_dur={CAUDA}[m];"
      f"[b]atrim={TV0:.3f}:{TV1:.3f},asetpts=PTS-STARTPTS,apad=pad_dur={CAUDA},{ECO},lowpass=f=6000,highpass=f=150,"
      f"volume=0.55,adelay={int(TV0 * 1000)}:all=1[w];[m][w]amix=inputs=2:normalize=0:duration=first[aout]")
# quadro congelado como imagem (o tpad do ffmpeg 7 do GitHub não congelava)
run(["ffmpeg", "-v", "error", "-y", "-ss", f"{TF - 0.05:.3f}", "-i", OUT + "dentro.mp4", "-frames:v", "1", OUT + "congela.png"])
run(["ffmpeg", "-v", "error", "-y", "-i", OUT + "dentro.mp4", "-loop", "1", "-framerate", "30", "-t", f"{TV1 - TF + CAUDA + 0.2:.3f}",
     "-i", OUT + "congela.png", "-filter_complex", fc, "-map", "[vout]", "-map", "[aout]",
     "-t", f"{TV1 + CAUDA:.3f}", *enc, OUT + f"gancho-{W}.mp4"])
print("pronto:", OUT + f"gancho-{W}.mp4", "| exposeds:", round(T, 2), "s")
