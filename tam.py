"""Gera tam.wav: batida dramática ("TAM!") — acorde de metais em ré menor + grave de impacto, com eco curto."""
import math, wave, struct
SR, DUR = 48000, 1.8
notas = [73.4, 146.8, 220.0, 293.7, 349.2]          # Ré1, Ré2, Lá2, Ré3, Fá3
amost = []
for n in range(int(SR * DUR)):
    t = n / SR
    env = min(1, t / 0.008) * math.exp(-2.6 * t)
    v = 0
    for f in notas:
        for h in range(1, 7):                          # harmônicos = som de metal (brass)
            v += math.sin(2 * math.pi * f * h * t * (1 + 0.002 * h)) / (h ** 1.3)
    v = v / 9 * env
    fb = 55 * (1 + 1.5 * math.exp(-18 * t))            # grave que cai (impacto)
    v += 0.9 * math.sin(2 * math.pi * fb * t) * math.exp(-4 * t) * min(1, t / 0.004)
    amost.append(v)
eco = [0.0] * len(amost)                               # sala: 3 ecos curtos
for i, v in enumerate(amost):
    eco[i] = v + sum(g * amost[i - d] for d, g in ((int(SR * .061), .35), (int(SR * .113), .25), (int(SR * .179), .18)) if i >= d)
pk = max(abs(x) for x in eco)
with wave.open("tam.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(b"".join(struct.pack("<hh", s, s) for s in (int(x / pk * 0.5 * 32767) for x in eco)))
