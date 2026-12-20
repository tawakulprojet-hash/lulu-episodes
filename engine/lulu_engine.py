#!/usr/bin/env python3
"""Moteur d'episodes « Le Monde de Lulu » : voix (Kokoro), musique, dessin (cairo), video (ffmpeg).

Usage : python3 lulu_engine.py episodes/episode_10.json out.mp4
Le JSON decrit l'episode (voir episodes/episode_10.json).
"""
import json, math, os, random, subprocess, sys, wave, shutil, tempfile
import numpy as np
import cairocffi as cairo

W, H, FPS = 1280, 720, 30
SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.environ.get("LULU_MODELS", os.path.join(HERE, "models"))

# ----------------------------------------------------------------- dessin
def hexc(h, a=1.0):
    h = h.lstrip('#')
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)

def fill(ctx, col, a=None):
    c = hexc(col) if isinstance(col, str) else col
    if a is not None:
        c = (c[0], c[1], c[2], a)
    ctx.set_source_rgba(*c)

def ell(ctx, cx, cy, rx, ry, col, rot=0, a=None, stroke=None, lw=0):
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(rot); ctx.scale(max(rx, 0.01), max(ry, 0.01))
    ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
    fill(ctx, col, a)
    if stroke:
        ctx.fill_preserve(); fill(ctx, stroke); ctx.set_line_width(lw); ctx.stroke()
    else:
        ctx.fill()

def rrect(ctx, x, y, w, h, r, col, a=None, stroke=None, lw=0):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()
    fill(ctx, col, a)
    if stroke:
        ctx.fill_preserve(); fill(ctx, stroke); ctx.set_line_width(lw); ctx.stroke()
    else:
        ctx.fill()

def poly(ctx, pts, col, a=None):
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.close_path(); fill(ctx, col, a); ctx.fill()

PALETTES = {
    "lulu":  dict(body="#F6B5CB", belly="#FDE2EB", inner="#EE86A6", cheek="#F2799C"),
    "titou": dict(body="#9CC6F0", belly="#DDEBFB", inner="#6FA6DD", cheek="#F48FB1"),
    "maman": dict(body="#F7CB91", belly="#FDEBD0", inner="#EFA95C", cheek="#F2799C"),
    "prof":  dict(body="#CFC4EA", belly="#EEE9F8", inner="#A99AD6", cheek="#F2799C"),
    "papa":  dict(body="#B7DDB0", belly="#E6F4E2", inner="#86C07C", cheek="#F2799C"),
}

def bunny(ctx, x, y, sc, pal, facing=1, mouth=0.0, blink=0.0, armL=0.15, armR=0.15,
          bob=0.0, accessory=None, rot=0.0):
    p = PALETTES[pal]
    ctx.save()
    ctx.translate(x, y + bob); ctx.rotate(rot); ctx.scale(sc * facing, sc)
    # ombre
    ell(ctx, 0, 2, 70, 12, "#000000", a=0.10)
    # oreilles
    for s in (-1, 1):
        ell(ctx, s * 32, -250, 17, 52, p["body"], rot=s * 0.14)
        ell(ctx, s * 32, -248, 8.5, 36, p["inner"], rot=s * 0.14, a=0.85)
    # pieds
    for s in (-1, 1):
        ell(ctx, s * 28, -10, 30, 16, p["body"])
    # corps
    ell(ctx, 0, -85, 60, 74, p["body"])
    ell(ctx, 0, -80, 38, 52, p["belly"])
    # accessoire corps
    if accessory == "apron":
        rrect(ctx, -40, -125, 80, 85, 14, "#FFFFFF", a=0.95)
        rrect(ctx, -40, -125, 80, 14, 7, "#F58FAE")
        ell(ctx, 0, -75, 11, 11, "#F58FAE", a=0.9)
    if accessory == "scarf":
        rrect(ctx, -46, -128, 92, 16, 8, "#F27AA3")
    # bras
    for s in (-1, 1):
        a = armL if s == -1 else armR
        ctx.save(); ctx.translate(s * 54, -125); ctx.rotate(-s * a)
        ell(ctx, 0, 28, 15, 36, p["body"])
        ctx.restore()
    # tete
    ell(ctx, 0, -172, 66, 55, p["body"])
    # joues
    for s in (-1, 1):
        ell(ctx, s * 44, -160, 12, 8.5, p["cheek"], a=0.55)
    # yeux
    for s in (-1, 1):
        ry = 11 * max(0.12, 1 - blink)
        ell(ctx, s * 24, -180, 8.5, ry, "#2E2233")
        if blink < 0.5:
            ell(ctx, s * 24 - 2.6, -184, 3, 3.3, "#FFFFFF")
    # nez
    ell(ctx, 0, -168, 6.5, 4.5, "#E8708F")
    # bouche
    if mouth < 0.12:
        ctx.new_path(); ctx.move_to(-11, -158); ctx.curve_to(-6, -149, 6, -149, 11, -158)
        fill(ctx, "#5A2A3C"); ctx.set_line_width(3.2); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
    else:
        ell(ctx, 0, -156, 9 + 7 * mouth, 3 + 12 * mouth, "#5A2A3C")
        ell(ctx, 0, -156 + 6 * mouth, 6 + 4 * mouth, 3 + 4 * mouth, "#F0708F")
    # accessoires tete
    if accessory == "hat":
        poly(ctx, [(-34, -218), (34, -218), (0, -300)], "#FFD54A")
        for i in range(3):
            ell(ctx, -14 + i * 14, -240 - (i % 2) * 14, 5, 5, "#F2557A")
        ell(ctx, 0, -302, 9, 9, "#F2557A")
    if accessory == "glasses":
        for s in (-1, 1):
            ell(ctx, s * 24, -180, 18, 17, (0, 0, 0, 0), stroke="#6B3F8F", lw=4)
        ctx.move_to(-6, -180); ctx.line_to(6, -180); fill(ctx, "#6B3F8F"); ctx.set_line_width(4); ctx.stroke()
    ctx.restore()

# --------------------------------------------------------------- decors
def sky_window(ctx, x, y, w, h, t=0, curtains=True):
    rrect(ctx, x - 10, y - 10, w + 20, h + 20, 14, "#FFFFFF")
    rrect(ctx, x, y, w, h, 8, "#8FD0F7")
    rrect(ctx, x, y + h * 0.62, w, h * 0.38, 4, "#9AD98C")
    ell(ctx, x + w * 0.72, y + h * 0.28, 22, 22, "#FFD54A")
    ell(ctx, x + w * 0.3, y + h * 0.3, 34, 14, "#FFFFFF"); ell(ctx, x + w * 0.38, y + h * 0.26, 24, 14, "#FFFFFF")
    ctx.set_line_width(8); fill(ctx, "#FFFFFF")
    ctx.move_to(x + w / 2, y); ctx.line_to(x + w / 2, y + h); ctx.stroke()
    ctx.move_to(x, y + h / 2); ctx.line_to(x + w, y + h / 2); ctx.stroke()
    if curtains:
        for s, cx in ((-1, x - 6), (1, x + w + 6)):
            poly(ctx, [(cx, y - 14), (cx + s * 46, y - 14), (cx + s * 30, y + h * 0.8), (cx, y + h * 0.9)], "#F8A9C4")

def clock(ctx, x, y, t):
    ell(ctx, x, y, 38, 38, "#FFFFFF", stroke="#E9B44C", lw=6)
    ctx.set_line_width(4); fill(ctx, "#3A3A4A"); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(x, y); ctx.line_to(x, y - 22); ctx.stroke()
    ctx.move_to(x, y); ctx.line_to(x + 16, y + 6); ctx.stroke()

def bg_kitchen():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    rrect(c, 0, 0, W, H, 0, "#DDF3E4")
    for i in range(0, W, 80):
        rrect(c, i, 0, 40, 520, 0, "#D3EEDB")
    rrect(c, 0, 500, W, 220, 0, "#E9C79B")
    for i in range(0, W, 160):
        rrect(c, i, 500, 4, 220, 0, "#DDB583")
    rrect(c, 0, 496, W, 10, 0, "#CFA876")
    sky_window(c, 90, 90, 230, 190)
    clock(c, 640, 120, 0)
    # etagere avec bocaux
    rrect(c, 760, 190, 300, 14, 6, "#C98F5E")
    for i, col in enumerate(["#F4A8B8", "#FFD36E", "#A5D8F3", "#B7E2A0"]):
        rrect(c, 780 + i * 68, 140, 50, 50, 10, col)
        rrect(c, 786 + i * 68, 130, 38, 14, 5, "#FFFFFF")
    # plan de travail
    rrect(c, 330, 360, 950, 150, 10, "#D69A62")
    rrect(c, 330, 350, 950, 24, 10, "#EDBE84")
    for i in range(4):
        rrect(c, 360 + i * 230, 392, 200, 105, 12, "#C98852")
        ell(c, 460 + i * 230, 420, 8, 8, "#F6D9A8")
    return s

def bg_living():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    rrect(c, 0, 0, W, H, 0, "#FFE5EE")
    for i in range(0, W, 90):
        rrect(c, i, 0, 45, 540, 0, "#FFDCE8")
    rrect(c, 0, 520, W, 200, 0, "#E7C08F")
    for i in range(0, W, 150):
        rrect(c, i, 520, 4, 200, 0, "#D9AE7B")
    rrect(c, 0, 516, W, 10, 0, "#CFA070")
    sky_window(c, 70, 110, 220, 190)
    # guirlande
    cols = ["#FF6F91", "#FFC75F", "#7BD389", "#6EC1F2", "#B692F6"]
    c.set_line_width(4); fill(c, "#9A7B5A")
    c.move_to(0, 40); c.curve_to(W * 0.3, 120, W * 0.7, 120, W, 40); c.stroke()
    for i in range(14):
        tt = (i + 0.5) / 14
        x = tt * W
        y = 40 + 3 * 80 * tt * (1 - tt) * 1.0 + 8
        poly(c, [(x - 22, y), (x + 22, y), (x, y + 52)], cols[i % 5])
    # tapis
    ell(c, 640, 640, 520, 60, "#F7C6D8", a=0.9)
    return s

# --------------------------------------------------------------- props
def draw_cake(ctx, x, y, t, candles=True, lit=True, sc=1.0, topping=True):
    ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc)
    ell(ctx, 0, 6, 150, 22, "#FFFFFF", stroke="#E3E3EE", lw=3)
    rrect(ctx, -115, -80, 230, 84, 14, "#F6A3BE")
    rrect(ctx, -115, -80, 230, 14, 7, "#FFFFFF")
    for i in range(7):
        ell(ctx, -96 + i * 32, -64, 14, 18, "#FFFFFF")
    rrect(ctx, -80, -150, 160, 72, 14, "#FFD9A8")
    rrect(ctx, -80, -150, 160, 14, 7, "#FFFFFF")
    for i in range(5):
        ell(ctx, -60 + i * 30, -134, 12, 16, "#FFFFFF")
    for i, col in enumerate(["#FF6F91", "#7BD389", "#6EC1F2", "#FFC75F", "#B692F6"]):
        ell(ctx, -62 + i * 31, -100, 6, 6, col)
    if topping:
        ell(ctx, 0, -158, 12, 12, "#E63757")
    if candles:
        for i, cx in enumerate((-45, 0, 45)):
            rrect(ctx, cx - 6, -204, 12, 50, 4, ["#6EC1F2", "#FFC75F", "#7BD389"][i])
            if lit:
                fl = 1 + 0.18 * math.sin(t * 14 + i * 2)
                ell(ctx, cx, -216, 8 * fl, 15 * fl, "#FF9F1C"); ell(ctx, cx, -214, 4, 8 * fl, "#FFE066")
    ctx.restore()

def draw_egg(ctx, x, y, s=1.0):
    ell(ctx, x, y, 17 * s, 22 * s, "#FFFFFF", stroke="#E6DCC8", lw=3)

def draw_bowl(ctx, x, y, fillcol=None, swirl=0.0, t=0.0):
    ctx.save(); ctx.translate(x, y)
    ell(ctx, 0, 0, 90, 14, "#000000", a=0.0)
    ctx.restore()
    if fillcol:
        ell(ctx, x, y - 38, 78, 17, fillcol)
        if swirl > 0:
            ctx.save(); ctx.translate(x, y - 38)
            ctx.set_line_width(5); ctx.set_line_cap(cairo.LINE_CAP_ROUND); fill(ctx, "#FFFFFF", 0.55)
            for k in range(3):
                a0 = t * 7 + k * 2.1
                ctx.new_path(); ctx.arc(0, 0, 14 + k * 17, a0, a0 + 1.6 + 0 * k)
                ctx.save(); ctx.scale(1, 0.23); ctx.restore()
                ctx.stroke()
            ctx.restore()
    # corps du bol
    ctx.new_path()
    ctx.move_to(x - 95, y - 44); ctx.curve_to(x - 90, y + 36, x + 90, y + 36, x + 95, y - 44); ctx.close_path()
    fill(ctx, "#7FBCEB"); ctx.fill_preserve(); fill(ctx, "#5FA3D8"); ctx.set_line_width(4); ctx.stroke()
    ell(ctx, x, y - 44, 95, 14, (0, 0, 0, 0), stroke="#5FA3D8", lw=4)
    ell(ctx, x - 40, y - 5, 10, 18, "#FFFFFF", a=0.35, rot=0.4)

def whisk(ctx, x, y, t):
    ctx.save(); ctx.translate(x, y); ctx.rotate(0.35 + 0.12 * math.sin(t * 9))
    rrect(ctx, -6, -150, 12, 80, 6, "#C0C6D0")
    for k in range(-2, 3):
        ctx.new_path(); ctx.move_to(0, -72); ctx.curve_to(k * 16, -40, k * 16, -20, 0, 0)
        fill(ctx, "#E4E8EE"); ctx.set_line_width(3); ctx.stroke()
    ctx.restore()

def puffs(ctx, x, y, p, col="#FFFFFF", n=7, spread=60):
    for i in range(n):
        ph = (p * 2.2 + i / n) % 1.0
        px = x + math.sin(i * 12.9) * spread * 0.6
        py = y + 70 * ph
        r = 6 + 10 * (1 - ph)
        ell(ctx, px, py, r, r, col, a=0.9 * (1 - ph) + 0.1)

def sparkle(ctx, x, y, r, col="#FFE066", a=1.0):
    ctx.save(); ctx.translate(x, y)
    poly(ctx, [(0, -r), (r * 0.25, -r * 0.25), (r, 0), (r * 0.25, r * 0.25), (0, r), (-r * 0.25, r * 0.25), (-r, 0), (-r * 0.25, -r * 0.25)], col, a)
    ctx.restore()

def draw_oven(ctx, x, y, glow=0.0, cake_in=0.0, t=0.0):
    rrect(ctx, x, y, 220, 210, 16, "#E7E9F0", stroke="#C6CAD6", lw=4)
    rrect(ctx, x + 14, y + 14, 192, 28, 8, "#CBD0DC")
    for i in range(3):
        ell(ctx, x + 44 + i * 66, y + 28, 10, 10, "#F2557A" if i == 1 else "#9AA2B5")
    rrect(ctx, x + 20, y + 62, 180, 120, 14, "#3B3F52")
    inner = "#5A4A3C" if glow < 0.05 else "#FF9F43"
    rrect(ctx, x + 30, y + 72, 160, 100, 10, inner, a=0.55 + 0.45 * glow)
    if glow > 0.05:
        rrect(ctx, x + 30, y + 72, 160, 100, 10, "#FFD27A", a=0.25 * glow * (0.8 + 0.2 * math.sin(t * 8)))
    if cake_in > 0:
        rrect(ctx, x + 55, y + 118, 110, 50, 14, "#F4C27A")
        ell(ctx, x + 110, y + 118, 55, 12 + 4 * cake_in, "#F9D9A0")
    rrect(ctx, x + 40, y + 52, 140, 8, 4, "#C6CAD6")

# --------------------------------------------------------------- texte
def font_set(ctx, bold=True, size=34, family="Poppins"):
    ctx.select_font_face(family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)

def text_runs(txt):
    runs, cur = [], ""
    for ch in txt:
        if ch in "♪♫":
            if cur: runs.append((cur, False)); cur = ""
            runs.append((ch, True))
        else:
            cur += ch
    if cur: runs.append((cur, False))
    return runs

def text_width(ctx, txt, size):
    w = 0
    for r, note in text_runs(txt):
        font_set(ctx, True, size, "DejaVu Sans" if note else "Poppins")
        w += ctx.text_extents(r)[4]
    return w

def draw_text(ctx, txt, x, y, size, col):
    for r, note in text_runs(txt):
        font_set(ctx, True, size, "DejaVu Sans" if note else "Poppins")
        ctx.move_to(x, y); fill(ctx, col); ctx.show_text(r)
        x += ctx.text_extents(r)[4]

LABELS = {"lulu": ("Lulu", "#E5578B"), "titou": ("Titou", "#2F7FD0"), "maman": ("Maman", "#E08A2E"),
          "prof": ("Maîtresse", "#7A5CC2"), "papa": ("Papa", "#4C9A45"),
          "narr": ("Narrateur", "#3E7C8C"), "song": ("Chanson", "#B97A12")}

def draw_subtitle(ctx, who, chunk, song=False):
    key = "song" if song else who
    label, lc = LABELS.get(key, LABELS["narr"])
    size = 33
    tw = text_width(ctx, chunk, size)
    bw = min(tw + 70, W - 80)
    bx = (W - bw) / 2; by = H - 98
    rrect(ctx, bx, by, bw, 62, 18, "#2B3447", a=0.93)
    draw_text(ctx, chunk, bx + (bw - tw) / 2, by + 43, size, "#FFFFFF")
    font_set(ctx, True, 15, "Poppins")
    lw = ctx.text_extents(label)[4] + 26
    rrect(ctx, (W - lw) / 2, by - 24, lw, 26, 13, lc, stroke="#FFFFFF", lw=2)
    font_set(ctx, True, 15, "Poppins"); fill(ctx, "#FFFFFF")
    ctx.move_to((W - lw) / 2 + 13, by - 5); ctx.show_text(label)

def chunks(text, maxc=46):
    words, out, cur = text.split(), [], ""
    for w_ in words:
        if len(cur) + len(w_) + 1 > maxc and cur:
            out.append(cur); cur = w_
        else:
            cur = (cur + " " + w_).strip()
    if cur: out.append(cur)
    return out or [text]

# --------------------------------------------------------------- audio
_kokoro = None
def tts(text, speed=0.95):
    global _kokoro
    if _kokoro is None:
        from kokoro_onnx import Kokoro
        _kokoro = Kokoro(os.path.join(MODELS, "kokoro-v1.0.onnx"), os.path.join(MODELS, "voices-v1.0.bin"))
    s, sr = _kokoro.create(text, voice="ff_siwis", speed=speed, lang="fr-fr")
    return np.asarray(s, dtype=np.float32), sr

VOICE_FX = {  # hauteur (pitch) et vitesse par personnage
    "lulu": dict(pitch=1.40, speed=0.98), "titou": dict(pitch=1.25, speed=0.95),
    "maman": dict(pitch=1.06, speed=0.93), "narr": dict(pitch=1.08, speed=0.93),
    "prof": dict(pitch=1.06, speed=0.93), "papa": dict(pitch=0.9, speed=0.92),
}

def read_wav(path):
    w = wave.open(path); n = w.getnframes(); d = np.frombuffer(w.readframes(n), dtype="<i2").astype(np.float32) / 32768
    if w.getnchannels() > 1: d = d.reshape(-1, w.getnchannels()).mean(1)
    return d

def make_voice(text, who, song, tmp, idx):
    fx = VOICE_FX.get(who, VOICE_FX["narr"])
    speed = fx["speed"] * (0.88 if song else 1.0)
    s, sr = tts(text, speed)
    raw = os.path.join(tmp, f"raw{idx}.wav"); out = os.path.join(tmp, f"v{idx}.wav")
    import soundfile as sf
    sf.write(raw, s, sr)
    af = f"rubberband=pitch={fx['pitch'] * (1.06 if song else 1.0)}:formant=preserved,highpass=f=90,acompressor=threshold=-18dB:ratio=3,loudnorm=I=-17:TP=-2:LRA=7"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", af, "-ar", str(SR), "-ac", "1", out], check=True)
    return read_wav(out)

def tone(freq, dur, kind="marimba", amp=0.3):
    n = int(dur * SR); t = np.arange(n) / SR
    if kind == "marimba":
        e = np.exp(-t * 7.0)
        y = (np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * freq * 3 * t) * np.exp(-t * 14) + 0.2 * np.sin(2 * np.pi * freq * 2 * t)) * e
    elif kind == "bass":
        e = np.minimum(1, t * 60) * np.exp(-t * 3.0)
        y = np.sin(2 * np.pi * freq * t) * e
    else:
        e = np.minimum(1, t * 40) * np.exp(-t * 2.2)
        y = np.sin(2 * np.pi * freq * t) * e
    return (y * amp).astype(np.float32)

def add(buf, start, sig):
    i = int(start * SR)
    if i >= len(buf): return
    j = min(len(buf), i + len(sig)); buf[i:j] += sig[:j - i]

NOTE = {"C": 261.63, "D": 293.66, "E": 329.63, "F": 349.23, "G": 392.0, "A": 440.0, "B": 493.88}

def make_music(total, seed=1, bpm=104, mood="happy"):
    rnd = random.Random(seed)
    buf = np.zeros(int((total + 2) * SR), dtype=np.float32)
    beat = 60 / bpm
    prog = [("C", ["C", "E", "G"]), ("F", ["F", "A", "C"]), ("G", ["G", "B", "D"]), ("C", ["C", "E", "G"])]
    scale = [261.63, 293.66, 329.63, 392.0, 440.0, 523.25, 587.33, 659.25]
    bar = 0; t = 0.0
    while t < total:
        root, tri = prog[bar % 4]
        r = NOTE[root] / 2
        add(buf, t, tone(r, beat * 1.8, "bass", 0.22)); add(buf, t + 2 * beat, tone(r * 1.5, beat * 1.8, "bass", 0.16))
        for k in range(8):
            if rnd.random() < 0.8:
                f = rnd.choice([n * (2 if rnd.random() < 0.3 else 1) for n in [NOTE[x] for x in tri]] + [rnd.choice(scale)])
                add(buf, t + k * beat / 2, tone(f, beat, "marimba", 0.16))
        for x in tri:
            add(buf, t, tone(NOTE[x] / 2, beat * 3.6, "pad", 0.035))
        t += 4 * beat; bar += 1
    return buf

def sfx(kind):
    rnd = np.random.RandomState(3)
    if kind == "pop":
        t = np.arange(int(0.18 * SR)) / SR
        return (np.sin(2 * np.pi * (500 + 900 * np.exp(-t * 30)) * t) * np.exp(-t * 22) * 0.5).astype(np.float32)
    if kind == "poof":
        n = int(0.35 * SR); t = np.arange(n) / SR
        return (rnd.randn(n) * np.exp(-t * 9) * 0.12).astype(np.float32)
    if kind == "ding":
        out = np.zeros(int(1.2 * SR), dtype=np.float32)
        add(out, 0, tone(1318.5, 1.2, "pad", 0.35)); add(out, 0, tone(1975.5, 1.0, "pad", 0.12))
        return out
    if kind == "tada":
        out = np.zeros(int(1.6 * SR), dtype=np.float32)
        for i, f in enumerate((523.25, 659.25, 783.99, 1046.5)):
            add(out, i * 0.09, tone(f, 1.2, "marimba", 0.35))
        return out
    if kind == "blow":
        n = int(0.8 * SR); t = np.arange(n) / SR
        return (rnd.randn(n) * np.sin(np.pi * np.minimum(1, t / 0.8)) * 0.10).astype(np.float32)
    if kind == "whoosh":
        n = int(0.6 * SR); t = np.arange(n) / SR
        return (rnd.randn(n) * np.sin(np.pi * t / 0.6) * 0.06).astype(np.float32)
    if kind == "boing":
        t = np.arange(int(0.3 * SR)) / SR
        return (np.sin(2 * np.pi * (300 + 250 * np.sin(t * 25)) * t) * np.exp(-t * 9) * 0.3).astype(np.float32)
    return np.zeros(10, dtype=np.float32)

# --------------------------------------------------------------- episode
def load_episode(path):
    return json.load(open(path, encoding="utf-8"))

def build_timeline(ep, tmp):
    lines = ep["lines"]; gap = ep.get("gap", 0.45); t = ep.get("lead", 0.6)
    voice = np.zeros(int((sum(0 for _ in lines) + 400) * SR), dtype=np.float32)
    tl = []
    for i, ln in enumerate(lines):
        a = make_voice(ln["text"], ln["who"], ln.get("song", False), tmp, i)
        dur = len(a) / SR
        add(voice, t, a)
        hop = SR // FPS
        nfr = int(dur * FPS) + 1
        env = np.array([np.sqrt(np.mean(a[k * hop:(k + 1) * hop] ** 2) + 1e-9) if len(a[k * hop:(k + 1) * hop]) else 1e-4 for k in range(nfr)])
        ref = np.percentile(env, 92) + 1e-6
        env = np.clip(env / ref, 0, 1.0)
        sm = env.copy()
        for k in range(1, len(sm)): sm[k] = 0.55 * env[k] + 0.45 * sm[k - 1]
        tl.append(dict(ln, start=t, dur=dur, env=sm))
        t += dur + gap + ln.get("pause", 0.0)
    total = t - gap + ep.get("tail", 2.5)
    voice = voice[:int(total * SR)]
    return tl, voice, total

SCENES = {}
def scene(name):
    def deco(fn): SCENES[name] = fn; return fn
    return deco

def mix_audio(tl, voice, total, ep, out_wav):
    music = make_music(total, seed=ep.get("seed", 1))[:len(voice)]
    mix = voice * 1.0 + music * 0.55
    # effets sonores
    for ln in tl:
        for fx in ln.get("sfx", []):
            add(mix, ln["start"] + fx["at"] * ln["dur"], sfx(fx["k"]) * fx.get("v", 1.0))
    peak = np.max(np.abs(mix)) + 1e-6
    mix = (mix / max(1.0, peak / 0.92) * 0.95).astype(np.float32)
    import soundfile as sf
    sf.write(out_wav, mix, SR)

def render(ep, out_mp4, scenes_module=None):
    tmp = tempfile.mkdtemp(prefix="lulu_")
    tl, voice, total = build_timeline(ep, tmp)
    wav = os.path.join(tmp, "mix.wav"); mix_audio(tl, voice, total, ep, wav)
    nframes = int(total * FPS)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
           "-movflags", "+faststart", "-shortest", out_mp4]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); ctx = cairo.Context(surf)
    cache = {}
    starts = [ln["start"] for ln in tl]
    for f in range(nframes):
        t = f / FPS
        # ligne courante : derniere commencee
        ci = 0
        for i, s_ in enumerate(starts):
            if t >= s_ - 0.05: ci = i
        ln = tl[ci]
        p = min(1.0, max(0.0, (t - ln["start"]) / ln["dur"]))
        speaking = ln["start"] <= t <= ln["start"] + ln["dur"]
        k = int((t - ln["start"]) * FPS)
        mouth = float(ln["env"][k]) if speaking and 0 <= k < len(ln["env"]) else 0.0
        ctx.save()
        SCENES[ln["scene"]](ctx, cache, t, ln, p, speaking, mouth, tl, ci)
        ctx.restore()
        # sous-titres
        if speaking:
            cs = chunks(ln["text"] if not ln.get("song") else "♪ " + ln["text"] + " ♪")
            tot = sum(len(c) for c in cs); acc = 0
            for c in cs:
                a0, a1 = acc / tot, (acc + len(c)) / tot; acc += len(c)
                if a0 <= p <= a1 + 1e-6 or c is cs[-1]:
                    draw_subtitle(ctx, ln["who"], c, ln.get("song", False)); break
        surf.flush()
        pr.stdin.write(bytes(surf.get_data()))
    pr.stdin.close(); pr.wait()
    shutil.rmtree(tmp, ignore_errors=True)
    return total

if __name__ == "__main__":
    import importlib.util
    ep = load_episode(sys.argv[1])
    sm = os.path.join(HERE, "scenes_lulu.py")
    spec = importlib.util.spec_from_file_location("scenes_lulu", sm); mod = importlib.util.module_from_spec(spec)
    sys.modules["lulu_engine"] = sys.modules[__name__]
    spec.loader.exec_module(mod)
    d = render(ep, sys.argv[2])
    print("duree", round(d, 1))
