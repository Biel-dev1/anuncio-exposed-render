#!/usr/bin/env python3
"""v2 profissional da parte narrada (ficha.md): 14 cenas HyperFrames, cada uma com zoom lento contínuo, nada vazio,
textos fino+gigante presos à fala. Cada cena tem LEAD s a mais no começo (sobreposição da transição feita no montar2.py).
Sem flash na tela (pedido do usuário): onde havia flash, corte seco.
Gera gh-render/cenas2/<nn-nome>/ (1 PC do GitHub por cena) + gh-render/cenas2/plano.json."""
import json, os, random, re, shutil
AQ = "/root/editor-video/anuncio-exposed/"
OUT = AQ + "gh-render/cenas2/"
IMG = "/root/editor-video/duelo-tiktok/assets/img"
ANX = AQ + "gh-render/anexos/"
GSAP = '<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>'
GOLD = "linear-gradient(180deg,#fff3c4 0%,#f3d77a 22%,#d4af37 50%,#9c7a22 78%,#e9c766 100%)"
LEAD = 0.4
OBS = "org_obscuro_2026-12-16-22-52-30_1797472350291.mp4"
SHE = "shelbygmbr_2026-12-16-22-51-30_1797472290434.mp4"
EXP = ["dapazz027_2026-12-16-22-51-45_1797472305823.mp4", "org.hydra000_2026-12-16-22-52-01_1797472321519.mp4",
       "orgwolze__2026-12-16-22-52-15_1797472335007.mp4", OBS, SHE]

# (nome, início, fim, transição de entrada) — tempos da narração
SC = [("abertura", 0.0, 4.3, None), ("hack", 4.3, 6.9, "slideleft"), ("some", 6.9, 8.74, "slideleft"),
      ("limpo", 8.74, 14.2, "slideleft"), ("dinheiro", 14.2, 16.9, "slideleft"), ("discord", 16.9, 22.8, "slideup"),
      ("xis", 22.8, 26.2, "fadeblack"), ("riscos", 26.2, 32.5, "slideleft"), ("existe", 32.5, 35.6, "circleopen"),
      ("lembra", 35.6, 39.4, "circleopen"), ("vs", 39.4, 45.6, None), ("cadeado", 45.6, 52.48, "slideleft"),
      ("vitoria", 52.48, 59.16, "slideup"), ("fim", 59.16, 64.9, "circleopen")]

BASE_CSS = """    #root { position: absolute; inset: 0; overflow: hidden; font-family: Montserrat, sans-serif; background: #070604; }
    #cam { position: absolute; inset: 0; transform-origin: 50% 45%; }
    .fino { font-weight: 300; color: #fff; letter-spacing: .01em; text-shadow: 0 4px 18px rgba(0,0,0,.9); }
    .gig { font-weight: 900; line-height: .95; background: """ + GOLD + """; -webkit-background-clip: text; background-clip: text; color: transparent; filter: drop-shadow(0 6px 0 #3d2b0c) drop-shadow(0 0 26px rgba(243,215,122,.55)); }
    .red { font-weight: 900; color: #ff3b30; text-shadow: 0 0 30px rgba(255,59,48,.7), 0 6px 0 #4a0d08; }
    .ctr { position: absolute; left: 0; width: 1080px; text-align: center; white-space: nowrap; }
    .lt { display: inline-block; }
    .bp { position: absolute; border-radius: 50%; background: #f3d77a; box-shadow: 0 0 12px 3px rgba(243,215,122,.7); }
    .glow { position: absolute; width: 900px; height: 900px; border-radius: 50%; background: radial-gradient(circle, rgba(212,175,55,.22) 0%, rgba(212,175,55,0) 65%); }"""

def particulas(seed, dur, n=34):
    r = random.Random(seed); h, j = [], []
    for i in range(n):
        x, y, s, o = r.uniform(20, 1060), r.uniform(0, 1920), r.uniform(3, 8), r.uniform(.2, .7)
        h.append(f'<div id="bp{i}" class="bp" style="left:{x:.0f}px;top:{y:.0f}px;width:{s:.1f}px;height:{s:.1f}px;opacity:{o:.2f}"></div>')
        j.append(f'tl.fromTo("#bp{i}", {{ y: 0, x: 0 }}, {{ y: {-r.uniform(150, 450):.0f}, x: {r.uniform(-40, 40):.0f}, duration: {dur}, ease: "none" }}, 0);')
    h += ['<div id="g1" class="glow" style="left:-300px;top:150px"></div>', '<div id="g2" class="glow" style="left:480px;top:1000px"></div>']
    j += [f'tl.fromTo("#g1", {{ x: 0, y: 0 }}, {{ x: 300, y: 200, duration: {dur}, ease: "sine.inOut" }}, 0);',
          f'tl.fromTo("#g2", {{ x: 0, y: 0 }}, {{ x: -360, y: -260, duration: {dur}, ease: "sine.inOut" }}, 0);']
    return "\n".join(h), "\n".join(j)

def letras(id_, txt, cls):
    return f'<span id="{id_}" class="{cls}">' + "".join(f'<span class="lt">{"&nbsp;" if c == " " else c}</span>' for c in txt) + "</span>"

def pisca(id_, t, seed=1, d=0.35):
    """letras aparecem piscando em ordem aleatória (técnica do estilo), terminando em t+d"""
    return (f'{{ const L = gsap.utils.toArray("#{id_} .lt"); const o = gsap.utils.shuffle(L.map((_, i) => i));'
            f' L.forEach((el, i) => {{ const k = o.indexOf(i) / L.length;'
            f' tl.fromTo(el, {{ opacity: 0 }}, {{ opacity: 1, duration: 0.02 }}, {t} + k * {d});'
            f' tl.to(el, {{ opacity: 0.25, duration: 0.02 }}, {t} + k * {d} + 0.05); tl.to(el, {{ opacity: 1, duration: 0.02 }}, {t} + k * {d} + 0.1); }}); }}')

def digita(id_, t, d=0.3):
    return (f'{{ const L = gsap.utils.toArray("#{id_} .lt"); L.forEach((el, i) => tl.fromTo(el, {{ opacity: 0, y: 14 }},'
            f' {{ opacity: 1, y: 0, duration: 0.08, ease: "power2.out" }}, {t} + i * {d} / L.length)); }}')

def entra(sel, t, de="y: 60", d=0.35):
    return f'tl.fromTo("{sel}", {{ opacity: 0, {de}, filter: "blur(14px)" }}, {{ opacity: 1, x: 0, y: 0, scale: 1, filter: "blur(0px)", duration: {d}, ease: "power3.out" }}, {t});'

def carimbo(sel, t, rot=-8):
    return (f'tl.fromTo("{sel}", {{ opacity: 0, scale: 2.4, rotation: {rot - 6} }}, {{ opacity: 1, scale: 1, rotation: {rot}, duration: 0.18, ease: "power4.in" }}, {t});'
            f'tl.fromTo("#cam", {{ x: 0, y: 0 }}, {{ keyframes: [{{ x: -14, y: 8, duration: 0.04 }}, {{ x: 12, y: -8, duration: 0.04 }}, {{ x: -6, y: 4, duration: 0.04 }}, {{ x: 0, y: 0, duration: 0.04 }}] }}, {t + 0.18});')

cenas = {}
def cena(nome, css, body, js, videos=(), parts=True):
    cenas[nome] = (css, body, js, videos, parts)

def clip_cena(nome, arquivo, ini, extras_css, extras_body, extras_js):
    """exposed num cartão de borda dourada; atrás, o mesmo vídeo desfocado e escuro enchendo a tela"""
    css = """    #bgv { position: absolute; left: -140px; top: -140px; width: 1360px; height: 2200px; object-fit: cover; filter: blur(34px) brightness(.32) saturate(.6); }
    #card { position: absolute; left: 110px; top: 420px; width: 860px; height: 860px; border-radius: 40px; overflow: hidden; border: 5px solid #d4af37; box-shadow: 0 30px 90px rgba(0,0,0,.85), 0 0 50px rgba(212,175,55,.35); }
    #card video { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
""" + extras_css
    body = f"""      <video id="bgv" class="clip" src="assets/{arquivo}" data-start="0" data-media-start="{ini - LEAD:.3f}" data-track-index="0" muted playsinline></video>
      <div id="card"><video id="fv" class="clip" src="assets/{arquivo}" data-start="0" data-media-start="{ini - LEAD:.3f}" data-track-index="1" muted playsinline></video></div>
""" + extras_body
    js = 'tl.fromTo("#card", { scale: 0.94 }, { scale: 1.02, duration: 9, ease: "sine.out" }, 0);\n' + extras_js
    cena(nome, css, body, js, videos=(arquivo,), parts=False)


# ================= v3: texto = a própria fala, palavra por palavra no tempo exato =================
# Cada cena tem uma ZONA só do texto (onde não tem nenhum objeto nem outro texto). Palavras-chave grandes e douradas.
# Gatilho: soco de zoom (#punch) em toda palavra-chave; tremida nas mais fortes.
FALA = json.load(open(ANX + "narracao-palavras.json"))
FIX = {"Rakudo": "hackudo"}
FALA = [(FIX.get(p["w"], p["w"]), p["s"], p["e"]) for p in FALA if p["w"] != "Ah,"]
def norm(w): return w.lower().strip(".,?!…:;").replace("...", "")
CHAVE = {"hack", "adm", "some", "hackudo", "limpo", "dinheiro", "tela", "atrasar", "x1", "mira", "sense", "time", "bom", "duo",
         "entrega", "existe", "campo", "minado", "valendo", "vivo", "duelo", "minas", "esconde", "abre", "dele", "servidor", "dobro",
         "cabeça", "moral", "18", "situação", "pior", "amigo", "repente"}
RED = {"hack", "some", "dinheiro", "atrasar"}
FORTE = {"hack", "some", "limpo", "dinheiro", "tela", "x1", "existe", "minado"}
RISCA = {"mira", "sense", "time", "bom", "duo", "entrega"}
ZONA = {"abertura": ("centro", 780), "hack": ("topo", 200), "some": ("topo", 200), "limpo": ("topo", 200), "dinheiro": ("topo", 200),
        "discord": ("baixo", 1340), "xis": ("baixo", 1330), "riscos": ("centro", 760), "existe": ("centro", 700),
        "lembra": ("topo", 150), "vs": ("baixo", 1130), "cadeado": ("baixo", 1220), "vitoria": ("baixo", 1180)}
TAM = {"topo": (52, 86), "centro": (68, 118), "baixo": (62, 104)}   # (palavra normal, palavra-chave)

KCSS = """    .kb { position: absolute; left: 0; width: 1080px; }
    .kl { position: relative; display: block; width: 1080px; text-align: center; white-space: nowrap; line-height: 1.2; margin-bottom: 10px; }
    .kw { display: inline-block; margin: 0 .14em; position: relative; font-weight: 800; color: #fff; text-shadow: 0 4px 18px rgba(0,0,0,.95), 0 0 2px #000; opacity: 0; }
    .kw.k { font-weight: 900; background: """ + GOLD + """; -webkit-background-clip: text; background-clip: text; color: transparent; text-shadow: none; filter: drop-shadow(0 5px 0 #3d2b0c) drop-shadow(0 0 22px rgba(243,215,122,.5)); }
    .kw.r { font-weight: 900; color: #ff3b30; background: none; filter: none; text-shadow: 0 0 26px rgba(255,59,48,.7), 0 5px 0 #4a0d08; }
    .kx { position: absolute; left: -4%; top: 50%; width: 108%; height: 14px; margin-top: -7px; background: #ff3b30; border-radius: 7px; transform-origin: left center; transform: scaleX(0); box-shadow: 0 0 20px rgba(255,59,48,.9); }"""

def kinetic(nome, a, b, lead):
    """blocos de até 2 linhas (linha: até 3 palavras ou até a pontuação); cada palavra entra no seu tempo"""
    zona, y0 = ZONA[nome]; fn, fk = TAM[zona]
    ws = [w for w in FALA if a - 0.05 <= w[1] < b - 0.05]
    linhas, cur = [], []
    for i, w in enumerate(ws):
        cur.append(w)
        if re.search(r"[.,?!…]$", w[0]) or len(cur) >= 3 or i == len(ws) - 1: linhas.append(cur); cur = []
    blocos, cb = [], []
    for ln in linhas:
        cb.append(ln)
        if len(cb) == 2 or re.search(r"[.?!…]$", ln[-1][0]): blocos.append(cb); cb = []
    if cb: blocos.append(cb)
    h, j = [], []
    T0 = lambda t: round(t - a + lead, 3)
    for bi, bl in enumerate(blocos):
        h.append(f'<div id="kb{bi}" class="kb" style="top:{y0}px">')
        for ln in bl:
            h.append('<div class="kl ctr" style="position:relative">')
            for w, s, e in ln:
                n = norm(w); cls = "kw" + (" k" if n in CHAVE else "") + (" r" if n in RED else "")
                txt = w.upper() if n in CHAVE else w
                wid = f"w{int(s * 100)}"
                xx = '<div class="kx"></div>' if (nome == "riscos" and n in RISCA) else ""
                h.append(f'<span id="{wid}" class="{cls}" style="font-size:{fk if n in CHAVE else fn}px">{txt}{xx}</span>')
                t = max(0.02, T0(s) - 0.05)
                if n in CHAVE:
                    j.append(f'tl.fromTo("#{wid}", {{ opacity: 0, scale: 1.7, filter: "blur(10px)" }}, {{ opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.16, ease: "power3.out" }}, {t});')
                    j.append(f'tl.to("#punch", {{ keyframes: [{{ scale: 1.035, duration: 0.07, ease: "power2.out" }}, {{ scale: 1, duration: 0.22, ease: "power2.inOut" }}] }}, {t});')
                    if n in FORTE:
                        j.append(f'tl.to("#punch", {{ keyframes: [{{ x: -12, y: 7, duration: .04 }}, {{ x: 10, y: -6, duration: .04 }}, {{ x: -5, y: 3, duration: .04 }}, {{ x: 0, y: 0, duration: .04 }}] }}, {t + 0.12});')
                    if xx:
                        j.append(f'tl.fromTo("#{wid} .kx", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.14, ease: "power2.out" }}, {T0(e) + 0.02});')
                else:
                    j.append(f'tl.fromTo("#{wid}", {{ opacity: 0, y: 26, filter: "blur(8px)" }}, {{ opacity: 1, y: 0, filter: "blur(0px)", duration: 0.14, ease: "power3.out" }}, {t});')
            h.append('</div>')
        h.append('</div>')
        if bi < len(blocos) - 1:
            nx = max(0.05, T0(blocos[bi + 1][0][0][1]) - 0.2)
            j.append(f'tl.to("#kb{bi}", {{ opacity: 0, y: -40, filter: "blur(10px)", duration: 0.15, ease: "power2.in" }}, {nx});')
        # bloco anda devagar enquanto está na tela (nada parado)
        j.append(f'tl.fromTo("#kb{bi}", {{ scale: 1 }}, {{ scale: 1.04, duration: 2.5, ease: "sine.out" }}, {max(0.02, T0(bl[0][0][1]) - 0.05)});')
    return "\n".join(h), "\n".join(j)

def T(nome, t):
    a = next(s[1] for s in SC if s[0] == nome); lead = 0 if next(s[3] for s in SC if s[0] == nome) is None else LEAD
    return round(t - a + lead, 3)

def tremer(sel, t, f=16):
    return f'tl.fromTo("{sel}", {{ x: 0 }}, {{ keyframes: [{{ x: -{f}, duration: .04 }}, {{ x: {f - 3}, duration: .04 }}, {{ x: -{f // 2}, duration: .04 }}, {{ x: 0, duration: .04 }}] }}, {t});'

ADMCSS = "#adm { position: absolute; left: 650px; top: 1215px; padding: 16px 34px; border-radius: 22px; background: #5865f2; color: #fff; font-weight: 900; font-size: 52px; box-shadow: 0 12px 40px rgba(0,0,0,.7); }"
def clip_cena(nome, arquivo, ini, extras_css, extras_body, extras_js):
    css = """    #bgv { position: absolute; left: -140px; top: -140px; width: 1360px; height: 2200px; object-fit: cover; filter: blur(34px) brightness(.32) saturate(.6); }
    #card { position: absolute; left: 110px; top: 440px; width: 860px; height: 860px; border-radius: 40px; overflow: hidden; border: 5px solid #d4af37; box-shadow: 0 30px 90px rgba(0,0,0,.85), 0 0 50px rgba(212,175,55,.35); }
    #card video { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
""" + extras_css
    body = f"""      <video id="bgv" class="clip" src="assets/{arquivo}" data-start="0" data-media-start="{ini - LEAD:.3f}" data-track-index="0" muted playsinline></video>
      <div id="card"><video id="fv" class="clip" src="assets/{arquivo}" data-start="0" data-media-start="{ini - LEAD:.3f}" data-track-index="1" muted playsinline></video></div>
""" + extras_body
    js = 'tl.fromTo("#card", { scale: 0.94 }, { scale: 1.02, duration: 9, ease: "sine.out" }, 0);\n' + extras_js
    cena(nome, css, body, js, videos=(arquivo,), parts=False)

# 1 abertura: mosaico P&B dos 5 exposeds no fundo, só a fala no centro
mos = "\n".join(f'      <video id="m{i}" class="clip mv" src="assets/{f}" data-start="0" data-media-start="{[0.5, 0.2, 0.3, 2.5, 5.0][i]}" data-track-index="{i}" muted playsinline style="left:{[0, 540, 0, 540, 270][i]}px;top:{[0, 0, 640, 640, 1280][i]}px"></video>' for i, f in enumerate(EXP))
cena("abertura", """    .mv { position: absolute; width: 540px; height: 640px; object-fit: cover; filter: grayscale(1) blur(6px) brightness(.38); }
    #veu { position: absolute; inset: 0; background: radial-gradient(ellipse 700px 600px at 50% 46%, rgba(7,6,4,.35), rgba(7,6,4,.92)); }""",
f"""{mos}
      <div id="veu"></div>""",
'tl.fromTo(".mv", { scale: 1.15 }, { scale: 1.0, duration: 4.5, ease: "sine.out" }, 0);', videos=EXP, parts=False)

# 2 hack: selo @ADM salta no "ADM"
clip_cena("hack", OBS, 10.48, "    " + ADMCSS + " #adm { opacity: 0; }", '      <div id="adm">@ADM</div>',
          f'tl.fromTo("#adm", {{ opacity: 0, scale: 2.2, rotation: 0 }}, {{ opacity: 1, scale: 1, rotation: 6, duration: 0.18, ease: "power4.in" }}, {T("hack", 6.58)});\n'
          f'tl.fromTo("#card", {{ borderColor: "#d4af37" }}, {{ borderColor: "#ff3b30", duration: 0.1, yoyo: true, repeat: 1 }}, {T("hack", 5.26)});')
# 3 some: o selo @ADM some com glitch no "some"
clip_cena("some", SHE, 71.64, "    " + ADMCSS + " #adm { transform: rotate(6deg); }", '      <div id="adm">@ADM</div>',
          f'tl.to("#adm", {{ keyframes: [{{ x: -12, opacity: .6, duration: .04 }}, {{ x: 10, opacity: .2, duration: .04 }}, {{ x: -6, opacity: .7, duration: .04 }}, {{ x: 30, opacity: 0, filter: "blur(10px)", duration: .12 }}] }}, {T("some", 8.08)});')
# 4 limpo: a borda do cartão vira verde no "limpo"
clip_cena("limpo", OBS, 13.08, "", "",
          f'tl.to("#card", {{ borderColor: "#2ecc71", boxShadow: "0 30px 90px rgba(0,0,0,.85), 0 0 70px rgba(46,204,113,.7)", duration: 0.15 }}, {T("limpo", 13.18)});')
# 5 dinheiro: moedas caindo do cartão no "dinheiro"
coins = "\n".join(f'      <div id="co{i}" class="co" style="left:{180 + i * 75}px"></div>' for i, _ in enumerate(range(10)))
clip_cena("dinheiro", SHE, 21.62, "    .co { position: absolute; top: 1150px; width: 64px; height: 64px; border-radius: 50%; background: radial-gradient(circle at 35% 35%, #fff3c4, #d4af37 55%, #7a5c14); border: 3px solid #5a4310; opacity: 0; }",
          coins, "\n".join(f'tl.set("#co{i}", {{ opacity: 1 }}, {T("dinheiro", 16.4) + (i % 4) * 0.04:.2f}); tl.to("#co{i}", {{ y: {700 + (i * 37) % 200}, rotation: {(i * 73) % 300 - 150}, opacity: 0, duration: 0.6, ease: "power2.in" }}, {T("dinheiro", 16.4) + (i % 4) * 0.04:.2f});' for i in range(10)))

# 6 discord: o diálogo de verdade
msgs = [("jogador_chorão", "#e06c75", "quero tela, tá xitado", 17.05), ("ADM", "#f3d77a", "escolhe a call", 18.3),
        ("jogador_limpo", "#8fd18f", "ahh, vai pedir tela só pra atrasar o lado, irmão? eu dei só peito", 19.3)]
def palavras(id_, txt):
    return f'<span id="{id_}">' + " ".join('<span style="display:inline-block">' + "".join(f'<span class="lt">{c}</span>' for c in w) + "</span>" for w in txt.split()) + "</span>"
mh = "\n".join(f'''        <div id="dm{i}" class="msg"><div class="ava" style="background:{c}"></div><div><div class="who" style="color:{c}">{n}<span class="hr">hoje às 22:5{i}</span></div><div class="txt">{palavras(f"dt{i}", t)}</div></div></div>''' for i, (n, c, t, _) in enumerate(msgs))
cena("discord", """    #dc { position: absolute; left: 70px; top: 200px; width: 940px; height: 1060px; border-radius: 28px; background: #313338; box-shadow: 0 40px 100px rgba(0,0,0,.85), 0 0 0 3px rgba(212,175,55,.35); overflow: hidden; }
    #dc-top { height: 96px; background: #2b2d31; border-bottom: 2px solid #1f2023; color: #f2f3f5; font: 800 40px/96px Montserrat, sans-serif; padding-left: 36px; }
    #dc-top span { color: #80848e; margin-right: 10px; }
    #dc-list { padding: 30px 36px; }
    .msg { display: flex; gap: 26px; margin-bottom: 34px; opacity: 0; }
    .ava { width: 84px; height: 84px; border-radius: 50%; flex: none; }
    .who { font: 800 34px/1.2 Montserrat, sans-serif; } .hr { color: #80848e; font-size: 24px; font-weight: 600; margin-left: 16px; }
    .txt { color: #dbdee1; font: 600 40px/1.3 Montserrat, sans-serif; margin-top: 6px; }""",
f"""      <div id="dc"><div id="dc-top"><span>#</span>ap-x1-sala-3</div><div id="dc-list">
{mh}
      </div></div>""",
"\n".join(f'tl.fromTo("#dm{i}", {{ opacity: 0, y: 40 }}, {{ opacity: 1, y: 0, duration: 0.25, ease: "power3.out" }}, {T("discord", t)});\n{digita(f"dt{i}", T("discord", t) + 0.1, 0.45 if len(msgs[i][2]) < 30 else 1.1)}' for i, (_, _, _, t) in enumerate(msgs)) + f"""
tl.fromTo("#dc", {{ y: 30 }}, {{ y: -30, duration: 6.3, ease: "sine.inOut" }}, 0);""")

# 7 xis: disco dourado com a coroa do app (sem texto dentro)
crown = '<svg class="crown" viewBox="0 0 200 130" width="230" height="150"><defs><linearGradient id="CRG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff3c4"/><stop offset=".45" stop-color="#e2bd4c"/><stop offset="1" stop-color="#9c7a22"/></linearGradient></defs><path d="M10 40 L55 80 L100 10 L145 80 L190 40 L170 115 L30 115 Z" fill="url(#CRG)" stroke="#3d2b0c" stroke-width="4"/><circle cx="10" cy="38" r="10" fill="url(#CRG)"/><circle cx="100" cy="10" r="10" fill="url(#CRG)"/><circle cx="190" cy="38" r="10" fill="url(#CRG)"/></svg>'
cena("xis", """    #disco { position: absolute; left: 215px; top: 420px; width: 650px; height: 650px; border-radius: 50%; background: radial-gradient(circle at 40% 35%, #3a2f17, #15110a 70%); border: 8px solid #d4af37; box-shadow: 0 0 120px rgba(243,215,122,.45); }
    #dcr { position: absolute; left: 0; top: 230px; width: 634px; text-align: center; opacity: 0; } #dcr .crown { width: 320px; height: 210px; filter: drop-shadow(0 0 30px rgba(243,215,122,.8)); }""",
f"""      <div id="disco"><div id="dcr">{crown}</div></div>""",
f"""tl.fromTo("#disco", {{ scale: 0, rotation: -40 }}, {{ scale: 1, rotation: 0, duration: 0.7, ease: "power3.out" }}, {T("xis", 23.4)});
tl.to("#disco", {{ rotation: 12, duration: 3, ease: "sine.inOut" }}, {T("xis", 24.1)});
tl.fromTo("#dcr", {{ opacity: 0, scale: 0.3, y: -80 }}, {{ opacity: 1, scale: 1, y: 0, duration: 0.35, ease: "back.out(2.5)" }}, {T("xis", 25.28)});
tl.fromTo("#disco", {{ scale: 1 }}, {{ scale: 1.08, duration: 0.12, yoyo: true, repeat: 1 }}, {T("xis", 25.68)});""")

# 8 riscos: só a fala no centro, cada coisa riscada em vermelho quando é dita
cena("riscos", "", "", "")

# 9 existe: coroa caindo + brilho; a fala no centro
cena("existe", """    #ec { top: 470px; opacity: 0; } .crown { filter: drop-shadow(0 0 30px rgba(243,215,122,.8)); }
    #eg { position: absolute; left: 90px; top: 260px; width: 900px; height: 900px; border-radius: 50%; background: radial-gradient(circle, rgba(243,215,122,.5), rgba(243,215,122,0) 65%); opacity: 0; }""",
f"""      <div id="eg"></div>
      <div id="ec" class="ctr">{crown}</div>""",
f"""tl.fromTo("#ec", {{ opacity: 0, y: -260 }}, {{ opacity: 1, y: 0, duration: 0.5, ease: "bounce.out" }}, {T("existe", 33.5)});
tl.fromTo("#eg", {{ opacity: 0, scale: 0.4 }}, {{ opacity: 1, scale: 1, duration: 0.6, ease: "power3.out" }}, {T("existe", 33.6)});
tl.to("#eg", {{ scale: 1.15, opacity: 0.7, duration: 0.3, yoyo: true, repeat: 1 }}, {T("existe", 34.78)});""")

# 10 lembra: janela do campo minado antigo; mina no "Minado?"
n2, c2 = 9, 62; gb = n2 * c2
rev = [(4, 4), (4, 5), (3, 4), (5, 4), (4, 3), (3, 3), (5, 5), (3, 5), (5, 3), (2, 4), (6, 4)]
ot = "\n".join(f'<div id="lo{r}-{c}" class="ot" style="left:{c*c2}px;top:{r*c2}px"><div class="of">{"1" if (r+c)%3==0 else ""}</div></div>' for r in range(n2) for c in range(n2))
cena("lembra", f"""    #lw {{ position: absolute; left: {(1080-gb-24)//2}px; top: 560px; width: {gb+24}px; background: #c0c0c0; border: 4px solid #fff; border-right-color: #6c6c6c; border-bottom-color: #6c6c6c; box-shadow: 0 40px 100px rgba(0,0,0,.85); }}
    #lt {{ height: 46px; background: linear-gradient(90deg,#000a7a,#1084d0); color: #fff; font: 700 34px/46px Roboto, sans-serif; padding-left: 12px; }}
    #lb {{ height: 64px; display: flex; align-items: center; justify-content: center; }} #lf {{ width: 46px; height: 46px; border-radius: 50%; background: #ffe100; border: 3px solid #000; }}
    #lg {{ position: relative; left: 10px; width: {gb}px; height: {gb}px; margin-bottom: 10px; }}
    .ot {{ position: absolute; width: {c2}px; height: {c2}px; background: #c0c0c0; border: 6px solid #fff; border-right-color: #7b7b7b; border-bottom-color: #7b7b7b; }}
    .of {{ position: absolute; inset: -6px; background: #bdbdbd; border: 1px solid #8a8a8a; color: #0000ff; font: 900 34px/{c2}px Roboto, sans-serif; text-align: center; opacity: 0; }}
    #mina {{ position: absolute; left: {6*c2+8}px; top: {2*c2+8}px; width: {c2-16}px; height: {c2-16}px; border-radius: 50%; background: radial-gradient(circle at 35% 35%, #555, #000 60%); opacity: 0; }}""",
f"""      <div id="lw"><div id="lt">Campo Minado</div><div id="lb"><div id="lf"></div></div><div id="lg">
{ot}
        <div id="mina"></div>
      </div></div>""",
f"""tl.fromTo("#lw", {{ scale: 0.5, opacity: 0, rotation: -5, filter: "blur(12px)" }}, {{ scale: 1, opacity: 1, rotation: 0, filter: "blur(0px)", duration: 0.45, ease: "back.out(1.6)" }}, {T("lembra", 35.75)});
tl.to("#lw", {{ scale: 1.1, duration: 3.0, ease: "sine.inOut" }}, {T("lembra", 36.2)});
tl.fromTo("{','.join(f'#lo{r}-{c} .of' for r, c in rev)}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.04, stagger: 0.09 }}, {T("lembra", 37.3)});
tl.fromTo("#lo2-6", {{ background: "#c0c0c0" }}, {{ background: "#ff2b2b", duration: 0.05 }}, {T("lembra", 38.84)});
tl.fromTo("#mina", {{ opacity: 0, scale: 0.3 }}, {{ opacity: 1, scale: 1.2, duration: 0.12, ease: "back.out(3)" }}, {T("lembra", 38.84)});
{tremer("#lw", T("lembra", 38.9))}""")

# 11 vs: corte seco; cartões deslizam, VS soca no "x1"
cena("vs", """    .card { position: absolute; left: 140px; width: 800px; height: 280px; border-radius: 40px; background: linear-gradient(160deg,#2c2519,#120f0a); border: 3px solid #c9a646; box-shadow: 0 0 60px rgba(212,175,55,.3); display: flex; align-items: center; gap: 40px; padding: 0 50px; }
    #vt { top: 240px; transform: translateX(-900px); } #vb { top: 700px; transform: translateX(900px); flex-direction: row-reverse; text-align: right; }
    .av { width: 190px; height: 190px; border-radius: 50%; border: 8px solid #e2bd4c; background-size: cover; background-position: center; flex: none; }
    .nm { font-weight: 900; font-size: 56px; color: #fff; } .sb { font-weight: 700; font-size: 28px; color: #f3d77a; margin-top: 12px; letter-spacing: .06em; } .info { flex: 1; }
    #vs { top: 545px; font-size: 150px; }
    #rays { position: absolute; left: 190px; top: 220px; width: 700px; height: 700px; border-radius: 50%; background: repeating-conic-gradient(rgba(243,215,122,.5) 0 6deg, rgba(243,215,122,0) 6deg 18deg); -webkit-mask: radial-gradient(circle, #000 10%, rgba(0,0,0,0) 68%); mask: radial-gradient(circle, #000 10%, rgba(0,0,0,0) 68%); opacity: 0; }""",
"""      <div id="rays"></div>
      <div id="vt" class="card"><div class="av" style="background-image:url(assets/img/av_shark.jpg)"></div><div class="info"><div class="nm">FORASHARK</div><div class="sb">ADVERSÁRIO</div></div></div>
      <div id="vb" class="card"><div class="av" style="background-image:url(assets/img/av_dono.jpg)"></div><div class="info"><div class="nm">VOCÊ</div><div class="sb">PRONTO PRO DUELO</div></div></div>
      <div id="vs" class="ctr"><span class="gig">VS</span></div>""",
f"""tl.fromTo("#vt", {{ x: -900, filter: "blur(16px)" }}, {{ x: 0, filter: "blur(0px)", duration: 0.45, ease: "power4.out" }}, {T("vs", 39.42)});
tl.fromTo("#vb", {{ x: 900, filter: "blur(16px)" }}, {{ x: 0, filter: "blur(0px)", duration: 0.45, ease: "power4.out" }}, {T("vs", 39.55)});
tl.fromTo("#vs", {{ scale: 3.5, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.2, ease: "power4.in" }}, {T("vs", 41.2)});
tl.fromTo("#rays", {{ opacity: 0, scale: 0.3, rotation: 0 }}, {{ opacity: 1, scale: 1.2, rotation: 60, duration: 0.8, ease: "power3.out" }}, {T("vs", 41.4)});
tl.to("#rays", {{ opacity: 0.4, rotation: 200, duration: 4, ease: "none" }}, {T("vs", 42.2)});
{tremer("#vt, #vb", T("vs", 41.4), 18)}
tl.fromTo("#vt .av", {{ scale: 1 }}, {{ scale: 1.12, duration: .15, yoyo: true, repeat: 1 }}, {T("vs", 42.18)});""")

# 12 cadeado — regra certa: você ESCONDE as minas no SEU tabuleiro; ABRE casas no tabuleiro DELE (só casa segura); minas ficam no servidor
minas = [(0, 3), (2, 1), (3, 4), (4, 0)]
lock = '<svg viewBox="0 0 60 70" width="62" height="72"><rect x="8" y="30" width="44" height="36" rx="6" fill="#f3d77a" stroke="#3d2b0c" stroke-width="4"/><path d="M18 30 V20 a12 12 0 0 1 24 0 V30" fill="none" stroke="#f3d77a" stroke-width="7"/><circle cx="30" cy="47" r="5" fill="#3d2b0c"/></svg>'
def tab(id_, cor):
    return f'<div id="{id_}" class="tb">' + "".join(f'<div class="tile" style="left:{c*123}px;top:{r*123}px;border-color:{cor}"></div>' for r in range(5) for c in range(5))
seu = tab("seu", "rgba(243,215,122,.55)") + "".join(f'<div class="lk" style="left:{c*123+23}px;top:{r*123+18}px">{lock}</div>' for r, c in minas) + "</div>"
abre = [(1, 1, "1"), (1, 2, "2"), (2, 3, "1"), (3, 1, "1")]
dele = tab("dele", "rgba(255,90,74,.6)") + "".join(f'<div id="ab{i}" class="ab" style="left:{c*123}px;top:{r*123}px">{n}</div>' for i, (r, c, n) in enumerate(abre)) + "</div>"
srv = '<svg viewBox="0 0 120 150" width="150" height="190"><rect x="10" y="10" width="100" height="38" rx="8" fill="#2a2214" stroke="#d4af37" stroke-width="4"/><rect x="10" y="56" width="100" height="38" rx="8" fill="#2a2214" stroke="#d4af37" stroke-width="4"/><rect x="10" y="102" width="100" height="38" rx="8" fill="#2a2214" stroke="#d4af37" stroke-width="4"/><circle cx="90" cy="29" r="6" fill="#2ecc71"/><circle cx="90" cy="75" r="6" fill="#2ecc71"/><circle cx="90" cy="121" r="6" fill="#2ecc71"/></svg>'
cena("cadeado", """    .tb { position: absolute; left: 240px; top: 420px; width: 600px; height: 600px; }
    .tile { position: absolute; width: 108px; height: 108px; border-radius: 10px; background: linear-gradient(160deg,#4a3d22 0%,#2a2214 60%,#1a150c 100%); border: 3px solid; box-shadow: inset 0 2px 0 rgba(255,240,190,.25); }
    .lk { position: absolute; opacity: 0; filter: drop-shadow(0 0 14px rgba(243,215,122,.9)); }
    .ab { position: absolute; width: 108px; height: 108px; border-radius: 10px; background: #0d0b07; border: 3px solid rgba(46,204,113,.7); color: #2ecc71; font: 900 50px/102px Montserrat, sans-serif; text-align: center; opacity: 0; }
    #dele { opacity: 0; } #sv { position: absolute; left: 465px; top: 620px; opacity: 0; filter: drop-shadow(0 0 30px rgba(243,215,122,.6)); }
    #sv .lk2 { position: absolute; left: 44px; top: -70px; }""",
f"""      {seu}
      {dele}
      <div id="sv">{srv}<div class="lk2">{lock}</div></div>""",
f"""tl.fromTo(".tb", {{ rotationZ: -4, scale: 0.94 }}, {{ rotationZ: 4, scale: 1.02, duration: 7.3, ease: "sine.inOut" }}, 0);
tl.fromTo("#seu .lk", {{ opacity: 0, scale: 0.3 }}, {{ opacity: 1, scale: 1, duration: 0.15, ease: "back.out(3)", stagger: 0.14 }}, {T("cadeado", 46.02)});
tl.to("#seu .lk", {{ opacity: 0, duration: 0.2 }}, {T("cadeado", 46.85)});
tl.to("#seu", {{ scaleX: 0, duration: 0.14, ease: "power2.in" }}, {T("cadeado", 47.0)});
tl.fromTo("#dele", {{ opacity: 1, scaleX: 0 }}, {{ opacity: 1, scaleX: 1, duration: 0.14, ease: "power2.out" }}, {T("cadeado", 47.14)});
{"".join(f'tl.fromTo("#ab{i}", {{ opacity: 0, scale: 0.4 }}, {{ opacity: 1, scale: 1, duration: 0.12, ease: "back.out(3)" }}, {T("cadeado", t)});' for i, t in enumerate([47.2, 47.62, 47.8, 48.0]))}
tl.to("#dele", {{ opacity: 0.2, scale: 0.85, filter: "blur(6px)", duration: 0.3 }}, {T("cadeado", 49.1)});
tl.fromTo("#sv", {{ opacity: 0, y: 60, scale: 0.6 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.3, ease: "back.out(2)" }}, {T("cadeado", 49.28)});
tl.fromTo("#sv .lk2", {{ y: -200, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.3, ease: "bounce.out" }}, {T("cadeado", 50.04)});
tl.to("#sv", {{ scale: 1.1, duration: 0.15, yoyo: true, repeat: 1 }}, {T("cadeado", 50.96)});
tl.to("#sv", {{ scale: 1.1, duration: 0.15, yoyo: true, repeat: 1 }}, {T("cadeado", 52.16)});""")

# 13 vitoria — regra certa: o ADVERSÁRIO abre uma casa do SEU tabuleiro, é a sua mina, ele perde: VITÓRIA sua
cena("vitoria", """    .tb { position: absolute; left: 240px; top: 420px; width: 600px; height: 600px; }
    .tile { position: absolute; width: 108px; height: 108px; border-radius: 10px; background: linear-gradient(160deg,#4a3d22 0%,#2a2214 60%,#1a150c 100%); border: 3px solid rgba(243,215,122,.55); }
    .lk { position: absolute; opacity: .9; filter: drop-shadow(0 0 14px rgba(243,215,122,.9)); }
    #mao { position: absolute; left: 820px; top: 1000px; width: 130px; height: 130px; border-radius: 50%; border: 6px solid #ff5a4a; background: url(assets/img/av_shark.jpg) center/cover; box-shadow: 0 0 40px rgba(255,90,74,.7); opacity: 0; }
    #boom { position: absolute; left: 663px; top: 474px; width: 160px; height: 160px; margin: -80px 0 0 -80px; border-radius: 50%; background: radial-gradient(circle, #fff3c4 0%, #ffb020 35%, #ff3b30 65%, rgba(255,59,48,0) 72%); opacity: 0; }
    #vit { top: 150px; font-size: 150px; opacity: 0; }
    .cf { position: absolute; width: 18px; height: 30px; border-radius: 4px; }""",
f"""      {seu}
      <div id="boom"></div>
      <div id="mao"></div>
      <div id="vit" class="ctr">{letras("wl", "VITÓRIA", "gig")}</div>
""" + "\n".join(f'      <div id="cf{i}" class="cf" style="left:{(i*137)%1040+20}px;top:-60px;background:{["#f3d77a","#fff3c4","#d4af37","#ffffff"][i%4]}"></div>' for i in range(30)),
f"""tl.fromTo("#seu", {{ scale: 1.08, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.35, ease: "power3.out" }}, 0.05);
tl.set("#seu .lk", {{ opacity: 0.9 }}, 0);
tl.fromTo("#mao", {{ opacity: 0, x: 200, y: 300 }}, {{ opacity: 1, x: 0, y: 0, duration: 0.4, ease: "power3.out" }}, {T("vitoria", 53.3)});
tl.to("#mao", {{ x: -222, y: -591, duration: 0.6, ease: "power2.inOut" }}, {T("vitoria", 53.7)});
tl.to("#mao", {{ scale: 0.8, duration: 0.08, yoyo: true, repeat: 1 }}, {T("vitoria", 54.22)});
tl.to("#seu .tile:nth-child(4)", {{ background: "#ff2b2b", duration: 0.05 }}, {T("vitoria", 54.3)});
tl.fromTo("#boom", {{ opacity: 1, scale: 0.2 }}, {{ opacity: 0, scale: 5, duration: 0.6, ease: "power2.out" }}, {T("vitoria", 54.3)});
tl.to("#mao", {{ opacity: 0, scale: 0.3, rotation: 90, duration: 0.3 }}, {T("vitoria", 54.35)});
{tremer("#seu", T("vitoria", 54.32), 24)}
tl.to("#seu", {{ opacity: 0.18, scale: 0.9, filter: "blur(6px)", duration: 0.35 }}, {T("vitoria", 54.75)});
tl.fromTo("#vit", {{ opacity: 0, scale: 2, filter: "blur(14px)" }}, {{ opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.in" }}, {T("vitoria", 54.38)});
""" + "\n".join(f'tl.fromTo("#cf{i}", {{ y: 0, rotation: 0 }}, {{ y: {1000 + (i*53)%800}, rotation: {(i*97)%720 - 360}, duration: {2.4 + (i%5)*0.3:.1f}, ease: "power1.in" }}, {T("vitoria", 55.14) + (i%6)*0.07:.2f});' for i in range(30)))

# 14 fim
cena("fim", """    #fg { position: absolute; left: 90px; top: 250px; width: 900px; height: 900px; border-radius: 50%; background: radial-gradient(circle, rgba(243,215,122,.45), rgba(243,215,122,0) 65%); }
    #fc { top: 300px; } .crown { filter: drop-shadow(0 0 30px rgba(243,215,122,.8)); }
    #f1 { top: 470px; font-size: 190px; } #f2 { top: 660px; font-size: 108px; letter-spacing: .12em; }
    #fx { top: 850px; font-size: 72px; font-weight: 900; color: #fff; text-shadow: 0 6px 24px #000; }
    #fb { top: 980px; } #fb span { display: inline-block; padding: 26px 58px; border-radius: 70px; background: linear-gradient(90deg,#9c7a22,#e2bd4c 50%,#f3d77a); color: #120e06; font-weight: 900; font-size: 50px; box-shadow: 0 0 60px rgba(243,215,122,.6), 0 20px 50px rgba(0,0,0,.6); }
    #f18 { position: absolute; left: 440px; top: 1120px; width: 200px; height: 200px; border-radius: 50%; border: 10px solid #ff3b30; color: #fff; font: 900 86px/180px Montserrat, sans-serif; text-align: center; background: rgba(0,0,0,.6); box-shadow: 0 0 40px rgba(255,59,48,.6); }
    #shine { position: absolute; left: 0; top: 460px; width: 260px; height: 360px; background: linear-gradient(100deg, rgba(255,255,255,0), rgba(255,255,255,.5), rgba(255,255,255,0)); mix-blend-mode: overlay; }""",
f"""      <div id="fg"></div>
      <div id="fc" class="ctr">{crown}</div>
      <div id="f1" class="ctr"><span class="gig">DUELO</span></div>
      <div id="f2" class="ctr"><span class="gig">DE MINAS</span></div>
      <div id="fx" class="ctr">{letras("fxl", "X1 NA MORAL", "")}</div>
      <div id="fb" class="ctr" style="opacity:0"><span>duelomines.store</span></div>
      <div id="f18" style="opacity:0">18+</div>""",
f"""tl.fromTo("#f1, #f2", {{ scale: 1.6, opacity: 0, filter: "blur(16px)" }}, {{ scale: 1, opacity: 1, filter: "blur(0px)", duration: 0.35, ease: "power3.out", stagger: 0.08 }}, {T("fim", 59.16)});
tl.fromTo("#fc .crown", {{ y: -240, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.5, ease: "bounce.out" }}, {T("fim", 59.4)});
tl.fromTo("#f1, #f2", {{ filter: "brightness(1)" }}, {{ filter: "brightness(1.5)", duration: 0.25, yoyo: true, repeat: 1, ease: "sine.inOut" }}, {T("fim", 59.9)});
{digita("fxl", T("fim", 60.4), 0.6)}
tl.fromTo("#fb", {{ opacity: 0, scale: 0.4 }}, {{ opacity: 1, scale: 1, duration: 0.3, ease: "back.out(2.5)" }}, {T("fim", 61.5)});
tl.to("#fb span", {{ scale: 1.06, duration: 0.35, yoyo: true, repeat: 3, ease: "sine.inOut" }}, {T("fim", 61.9)});
tl.fromTo("#f18", {{ opacity: 0, scale: 2, rotation: -10 }}, {{ opacity: 1, scale: 1, rotation: 0, duration: 0.2, ease: "power4.in" }}, {T("fim", 63.3)});
tl.fromTo("#f1, #f2", {{ filter: "brightness(1)" }}, {{ filter: "brightness(1.5)", duration: 0.25, yoyo: true, repeat: 1, ease: "sine.inOut" }}, {T("fim", 63.8)});""")

# ---------- escreve um projeto por cena ----------
if os.path.exists(OUT): shutil.rmtree(OUT)
plano = []
for k, (nome, a, b, tr) in enumerate(SC):
    lead = 0 if tr is None else LEAD
    dur = round(b - a + lead, 3)
    css, body, js, videos, parts = cenas[nome]
    ph, pj = particulas(k + 3, dur) if parts else ("", "")
    kh, kj = kinetic(nome, a, b, lead) if nome in ZONA else ("", "")
    P = f"{OUT}{k:02d}-{nome}/"
    os.makedirs(P + "assets")
    shutil.copytree(IMG, P + "assets/img")
    for v in videos: os.link(ANX + v, P + "assets/" + v) if False else shutil.copy(ANX + v, P + "assets/" + v)
    html = f"""<!doctype html>
<html lang="pt-BR">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    {GSAP}
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1080px; height: 1920px; overflow: hidden; background: #070604; }}
{BASE_CSS}
{KCSS}
{css}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{dur}" data-width="1080" data-height="1920">
      <div id="cam"><div id="punch" style="position:absolute;inset:0">
{ph}
{body}
{kh}
      </div></div>
    </div>
    <script>
      document.querySelectorAll(".ctr, .rw").forEach(el => {{
        const rg = document.createRange(); rg.selectNodeContents(el); const w = rg.getBoundingClientRect().width; if (w <= 1000) return; const r = 1000 / w;
        [el, ...el.querySelectorAll("*")].forEach(n => {{ if (n === el || n.style.fontSize) n.style.fontSize = (parseFloat(getComputedStyle(n).fontSize) * r).toFixed(1) + "px"; }});
      }});
      document.fonts && document.fonts.ready.then(() => document.querySelectorAll(".ctr, .rw").forEach(el => {{ const rg = document.createRange(); rg.selectNodeContents(el); const w = rg.getBoundingClientRect().width; if (w <= 1000) return; const r = 1000 / w; [el, ...el.querySelectorAll("*")].forEach(n => {{ if (n === el || n.style.fontSize) n.style.fontSize = (parseFloat(getComputedStyle(n).fontSize) * r).toFixed(1) + "px"; }}); }}));
      window.__timelines = window.__timelines || {{}};
      const tl = gsap.timeline({{ paused: true }});
      tl.fromTo("#cam", {{ scale: 1.0 }}, {{ scale: 1.06, duration: {dur}, ease: "sine.inOut" }}, 0);
{pj}
{js}
{kj}
      tl.to({{}}, {{ duration: 0.01 }}, {dur - 0.01});
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
"""
    open(P + "index.html", "w").write(html)
    json.dump({"name": nome, "private": True, "type": "module"}, open(P + "package.json", "w"))
    json.dump({"$schema": "https://hyperframes.heygen.com/schema/hyperframes.json", "paths": {"assets": "assets"}, "media": {"autoProxy": True}}, open(P + "hyperframes.json", "w"))
    json.dump({"id": nome, "name": nome, "createdAt": "2026-12-17T19:00:00.000Z"}, open(P + "meta.json", "w"))
    plano.append({"pasta": f"{k:02d}-{nome}", "nome": nome, "ini": a, "fim": b, "transicao": tr, "lead": lead, "dur": dur})
json.dump({"lead": LEAD, "cenas": plano}, open(OUT + "plano.json", "w"), indent=1)
print("ok:", len(plano), "cenas", [p["pasta"] for p in plano])
