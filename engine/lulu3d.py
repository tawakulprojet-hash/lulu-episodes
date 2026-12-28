#!/usr/bin/env python3
"""Rendu 3D de « Le Monde de Lulu » : personnages et decors 3D (assets3d/, fabriques par build_assets.py),
meme JSON d'episode que lulu_engine.py, voix expressives, boite a musique, bandeaux.

Usage : python3 engine/lulu3d.py episodes/episode_NN.json videos/episode_NN.mp4
"""
import glob, math, os, random, shutil, subprocess, sys, tempfile
import cv2, numpy as np, parselmouth, soundfile as sf
from parselmouth.praat import call
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lulu_engine as E

W, H, FPS, SR = 1280, 720, 24, E.SR
E.FPS = FPS
ASSETS = os.path.join(HERE, "assets3d")

# ------------------------------------------------------------------ voix
VOIX = {"narr": (1.06, .88), "lulu": (1.2, .95), "titou": (1.3, .95), "maman": (1.0, .92), "papa": (.8, .9), "prof": (1.03, .92)}

def emotion(a, sr, kind):
    rng, shift, end, dur = {"neutre": (1.12, 1.0, 1.0, 1.0), "question": (1.2, 1.02, 1.30, 1.0), "surprise": (1.55, 1.10, 1.12, .96),
        "joie": (1.4, 1.07, 1.05, .93), "triste": (.75, .93, .88, 1.14), "doux": (1.05, .97, .95, 1.07), "recit": (1.25, 1.0, .95, 1.02)}[kind]
    snd = parselmouth.Sound(a.astype(np.float64), sr)
    m = call(snd, "To Manipulation", 0.01, 75, 600); pt = call(m, "Extract pitch tier")
    n = call(pt, "Get number of points")
    if n > 3:
        t = [call(pt, "Get time from index", i) for i in range(1, n + 1)]
        f = np.array([call(pt, "Get value at index", i) for i in range(1, n + 1)])
        med = np.median(f); g = med * shift * (f / med) ** rng
        x = np.clip((np.array(t) - (t[-1] - .45)) / .45, 0, 1); g = g * (1 + (end - 1) * x * x)
        call(pt, "Remove points between", 0, snd.duration)
        for ti, v in zip(t, g): call(pt, "Add point", ti, float(np.clip(v, 70, 600)))
        call([pt, m], "Replace pitch tier")
    d = call("Create DurationTier", "d", 0, snd.duration); call(d, "Add point", 0, dur); call([d, m], "Replace duration tier")
    return call(m, "Get resynthesis (overlap-add)").values[0]

def kind_of(text, who):
    low = text.lower().strip()
    if low.startswith(("oh non", "oh, non")) or "le pauvre" in low: return "triste"
    if low.startswith(("ne sois pas", "chut", "ce qui compte", "quand on")): return "doux"
    if low.startswith(("waouh", "oh !", "oh,", "ça alors", "oh là", "regarde")) or "regarde !" in low: return "surprise"
    if low.startswith(("oui", "bravo", "merci", "bonne", "youpi", "hourra", "voilà", "moi aussi", "bonjour", "et hop")): return "joie"
    if low.endswith("?") and who != "narr": return "question"
    if who == "narr": return "recit"
    if who in ("maman", "papa", "prof"): return "doux"
    return "joie" if low.endswith("!") else "neutre"

def make_voice(text, who, song, tmp, idx):
    f, speed = VOIX.get(who, VOIX["narr"])
    a, sr = E.tts(text, speed * (.85 if song else 1.0))
    a = emotion(a, sr, "neutre" if song else kind_of(text, who))
    raw, out = os.path.join(tmp, f"raw{idx}.wav"), os.path.join(tmp, f"v{idx}.wav")
    sf.write(raw, a, sr)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af",
        f"asetrate={int(sr * f)},aresample={SR},atempo={1 / f ** .8:.3f},loudnorm=I=-16:TP=-2", "-ar", str(SR), "-ac", "1", out], check=True)
    return E.read_wav(out)

def music_box(total, seed=1, **kw):
    m = np.zeros(int((total + 2) * SR), dtype=np.float32)
    mel = [72, 76, 79, 76, 77, 81, 79, 0, 74, 77, 81, 77, 79, 76, 72, 0]; bass = [48, 48, 53, 53, 50, 50, 55, 48]
    def note(midi, at, dur, g):
        f = 440 * 2 ** ((midi - 69) / 12); tt = np.arange(int(dur * SR)) / SR
        y = g * (np.sin(2 * np.pi * f * tt) + .3 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 3.5) * np.minimum(1, tt * 200)
        E.add(m, at, y.astype(np.float32))
    beat = .42
    for i in range(int(total / beat) + 1):
        if mel[i % 16]: note(mel[i % 16], i * beat, .9, .064)       # mix_audio multiplie par 0,55
        if i % 2 == 0: note(bass[(i // 2) % 8], i * beat, 1.0, .082)
    return m

E.make_voice = make_voice
E.make_music = music_box

# ------------------------------------------------------------------ images
def rgba(name):
    a = cv2.imread(os.path.join(ASSETS, name + ".png"), cv2.IMREAD_UNCHANGED)
    if a is None: sys.exit("image manquante : " + name)
    return a

_cache = {}
def cached(key, fn):
    if key not in _cache: _cache[key] = fn()
    return _cache[key]

def sprite(who, acc, v):
    return cached((who, acc, v), lambda: cv2.resize(rgba(f"{who}_{acc or 'x'}_{v}"), (420, 630), interpolation=cv2.INTER_AREA))

def over(fr, sp, x, y):
    h, w = sp.shape[:2]; x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0: return
    s = sp[y0 - y:y1 - y, x0 - x:x1 - x]; a = s[..., 3:].astype(np.uint16); r = fr[y0:y1, x0:x1]
    r[:] = ((s[..., :3] * a + r * (255 - a)) // 255).astype(np.uint8)

FONT = os.path.join(HERE, "Poppins-Bold.ttf")
def font(n): return cached(("font", n), lambda: ImageFont.truetype(FONT, n))
def rgb(c): return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
def bgra(im): return np.array(im)[..., [2, 1, 0, 3]]

NOM = {"narr": ("Narrateur", "2c6e7d"), "lulu": ("Lulu", "e0527f"), "titou": ("Titou", "2478c8"), "maman": ("Maman", "7b4bbd"),
       "papa": ("Papa", "2e8b57"), "prof": ("Maîtresse", "7a5cc2"), "song": ("Chanson", "b87b00")}

def crop(im):
    a = bgra(im); ys, xs = np.nonzero(a[..., 3])
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1], int(xs.min()), int(ys.min())

def overlay(who, text, song):
    def make():
        im = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(im); f = font(31)
        lines = E.chunks(text, 52)
        bw = max(d.textlength(l, font=f) for l in lines) + (120 if song else 48); top = 695 - 24 - 44 * len(lines)
        d.rounded_rectangle((640 - bw / 2, top, 640 + bw / 2, 695), 14, fill=(50, 56, 74, 235))
        for i, l in enumerate(lines): d.text((640, top + 34 + i * 44), l, font=f, fill=(255, 255, 255, 255), anchor="mm")
        if song:
            path = glob.glob("/usr/share/fonts/**/DejaVuSans-Bold.ttf", recursive=True)
            if path:
                nf = ImageFont.truetype(path[0], 30); lw = d.textlength(lines[0], font=f)
                for sx in (-1, 1): d.text((640 + sx * (lw / 2 + 24), top + 34), "♪", font=nf, fill=(255, 255, 255, 255), anchor="mm")
        name, col = NOM["song" if song else who]; pf = font(17); pw = d.textlength(name, font=pf) + 32
        d.rounded_rectangle((640 - pw / 2, top - 42, 640 + pw / 2, top - 9), 16, fill=rgb(col) + (255,), outline=(255, 255, 255, 255), width=3)
        d.text((640, top - 26), name, font=pf, fill=(255, 255, 255, 255), anchor="mm")
        return crop(im)
    return cached(("ov", who, text, song), make)

def card(title):
    def make():
        im = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(im)
        size = 60
        while size > 34 and d.textlength(title, font=font(size)) > 1100: size -= 2
        f = font(size); bw = max(780, d.textlength(title, font=f) + 90)
        d.rounded_rectangle((640 - bw / 2, 60, 640 + bw / 2, 182), 34, fill=(255, 250, 250, 245), outline=(245, 150, 170, 255), width=8)
        d.text((640, 120), title, font=f, fill=(232, 86, 128, 255), anchor="mm")
        pf = font(32); pw = d.textlength("Le Monde de Lulu", font=pf) + 60
        d.rounded_rectangle((640 - pw / 2, 198, 640 + pw / 2, 258), 30, fill=(33, 105, 200, 255), outline=(255, 255, 255, 255), width=4)
        d.text((640, 228), "Le Monde de Lulu", font=pf, fill=(255, 255, 255, 255), anchor="mm")
        return crop(im)
    return cached(("card", title), make)

def paste(fr, c): over(fr, c[0], c[1], c[2])

# ------------------------------------------------------------------ distribution par defaut
def C(n, x, acc=None): return {"n": n, "x": x, "acc": acc}
DEFAULT_CAST = {
    "garden": [C("lulu", 420), C("titou", 860)], "beach": [C("lulu", 420), C("titou", 860)],
    "classroom": [C("lulu", 260), C("titou", 520), C("prof", 1000, "glasses")],
    "bedroom": [C("lulu", 420), C("maman", 720)], "kitchen": [C("lulu", 320), C("maman", 830, "apron")],
    "living": [C("lulu", 330), C("titou", 640), C("maman", 950)],
}
SIZE = {"lulu": .9, "titou": .84, "maman": 1.08, "papa": 1.12, "prof": 1.08}

# ------------------------------------------------------------------ objets
PROP_W = {"ball": 90, "flower": 85, "bird": 105, "butterfly": 80, "sandcastle": 180, "crab": 120, "shell": 140, "fish": 100,
          "balloon": 80, "book": 110, "umbrella": 230}
FLOOR_PROPS = {"ball", "flower", "sandcastle", "crab", "shell", "book", "umbrella"}

def prop_sprite(k, x):
    name = f"balloon{int(x) % 4}" if k == "balloon" else k
    def make():
        a = rgba("p_" + name); ys, xs = np.nonzero(a[..., 3] > 8); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        s = PROP_W[k] / a.shape[1]
        return cv2.resize(a, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    return cached(("prop", name), make)

def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

def sparkle(fr, x, y, r, col=(100, 225, 255)):
    pts = [(x, y - r), (x + r * .25, y - r * .25), (x + r, y), (x + r * .25, y + r * .25), (x, y + r), (x - r * .25, y + r * .25), (x - r, y), (x - r * .25, y - r * .25)]
    cv2.fillPoly(fr, [np.array(pts, np.int32)], col, cv2.LINE_AA)

def heart(fr, x, y, r):
    pts = []
    for i in range(30):
        a = i / 30 * 2 * math.pi
        pts.append((x + r * math.sin(a) ** 3, y - r / 16 * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))))
    cv2.fillPoly(fr, [np.array(pts, np.int32)], (145, 111, 255), cv2.LINE_AA)

def draw_prop(fr, k, x, y, t, age):
    if k == "rainbow":
        q = ease(age / 1.5)
        for i, c in enumerate(["ff6f91", "ffa45c", "ffe066", "7bd389", "6ec1f2", "b692f6"]):
            r = 330 - i * 24
            cv2.ellipse(fr, (int(x), int(min(y, 450))), (r, r), 0, 180, 180 + 180 * q, rgb(c)[::-1], 24, cv2.LINE_AA)
    elif k == "star":
        for i in range(7):
            ph = (t * .8 + i / 7) % 1
            sparkle(fr, x + (i - 3) * 70 + 20 * math.sin(i * 3), y + 40 * math.sin(i * 2 + t), 6 + 14 * math.sin(math.pi * ph))
    elif k == "heart":
        for i in range(5):
            ph = (t * .5 + i / 5) % 1
            heart(fr, x + 60 * math.sin(i * 5 + t), y - 150 * ph, (12 + 4 * (i % 3)) * (1 - ph * .6))
    elif k == "snow":
        for i in range(80):
            cv2.circle(fr, (int((i * 163 + 20 * math.sin(t + i)) % W), int((i * 97 + t * (40 + i % 30)) % H)), 3 + i % 3, (255, 255, 255), -1, cv2.LINE_AA)
    elif k in PROP_W:
        sp = prop_sprite(k, x); h, w = sp.shape[:2]
        if y > 500: y -= 60
        if k == "ball": y -= 80 * abs(math.sin(t * 3.2))
        if k == "bird": x += 40 * math.sin(t * .9); y += 12 * math.sin(t * 2.1)
        if k == "butterfly": x += 110 * math.sin(t * .7); y += 40 * math.sin(t * 1.9)
        if k in ("crab", "fish"): x += 60 * math.sin(t * 1.3)
        if k == "balloon": y += 18 * math.sin(t * 1.4 + x)
        if k == "flower": 
            q = max(.05, ease(age)); sp = cv2.resize(sp, (w, max(2, int(h * q)))); h = sp.shape[0]
        top = y - h if k in FLOOR_PROPS else y - h / 2
        over(fr, sp, int(x - w / 2), int(top))

# ------------------------------------------------------------------ personnages
def draw_char(fr, c, t, ln, speaking, mouth, dance, enter, K=1.0):
    who = c["n"]
    if who not in SIZE: return
    phase = {"lulu": 0, "maman": 1.3, "papa": 2.1, "titou": .7, "prof": 1.9}[who]
    talking = speaking and ln["who"] == who
    song = speaking and ln.get("song")
    blink = ((t + phase) % 3.7) < .13
    open_ = talking and mouth > .2 and int(t * 9) % 3 != 2
    wave = bool(c.get("wave")) and speaking and int(t * 4) % 2 == 0
    v = ("wo" if open_ else "w") if wave else ("o" if open_ else ("b" if blink else "n"))
    x = c["x"]; hop = math.sin(t * 2 + phase * 3) * 3; sq = 1 + math.sin(t * 2.4 + phase * 3) * .008
    if talking: hop -= abs(math.sin(t * 7)) * 9
    if dance or song:
        ph = abs(math.sin(t * 4.2 + phase)); hop -= ph * 50; x += math.sin(t * 2.1 + phase * 3) * 30; sq = 1 + (ph - .4) * .05
    if enter < 1:
        start = -260 if x < 640 else W + 260
        x = start + (x - start) * (1 - (1 - enter) ** 3); hop -= abs(math.sin(enter * math.pi * 4)) * 50
    s = SIZE[who] * K * c.get("s", 1.25) / 1.25
    img = sprite(who, c.get("acc"), v)
    nw, nh = int(420 * s / sq), int(630 * s * sq)
    img = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA)
    feet = 600 + (c.get("y", 676) - 676) * .5
    k_ = max(.4, 1 + hop / 300)
    rx, ry = int(85 * s * k_), int(20 * s * k_)
    x0, x1 = max(0, int(x) - rx - 2), min(W, int(x) + rx + 2)
    if x1 > x0:
        y0, y1 = int(feet) - ry - 2, int(feet) + ry + 2
        roi = fr[y0:y1, x0:x1]; o = roi.copy()
        cv2.ellipse(o, (int(x) - x0, int(feet) - y0), (rx, ry), 0, 0, 360, (30, 40, 40), -1, cv2.LINE_AA)
        cv2.addWeighted(o, .25, roi, .75, 0, roi)
    over(fr, img, int(x - nw / 2), int(feet - nh * .885 + hop))

def confetti(fr, t, t0):
    rnd = random.Random(7)
    cols = [(145, 111, 255), (95, 199, 255), (137, 211, 123), (242, 193, 110), (246, 146, 182)]
    for i in range(70):
        x0 = rnd.uniform(0, W); v = rnd.uniform(90, 200); ph = rnd.uniform(0, 6); sz = rnd.uniform(7, 13); tt = t - t0 - rnd.uniform(0, 1.2)
        if tt < 0: continue
        box = cv2.boxPoints(((x0 + 30 * math.sin(tt * 2 + ph), (-20 + v * tt) % (H + 40)), (sz, sz / 2), (tt * 4 + ph) * 57))
        cv2.fillPoly(fr, [box.astype(np.int32)], cols[i % 5], cv2.LINE_AA)

def big_number(fr, n):
    cv2.circle(fr, (1140, 180), 64, (255, 255, 255), -1, cv2.LINE_AA); cv2.circle(fr, (1140, 180), 64, (145, 111, 255), 8, cv2.LINE_AA)
    def make():
        im = Image.new("RGBA", (W, H)); ImageDraw.Draw(im).text((1140, 180), str(n), font=font(78), fill=(255, 111, 145, 255), anchor="mm")
        return crop(im)
    paste(fr, cached(("num", n), make))

# ------------------------------------------------------------------ rendu
def title_cast(names):
    names = [n for n in names if n in SIZE] or ["lulu", "titou"]
    xs = {1: [640], 2: [510, 770], 3: [400, 640, 890]}.get(len(names)) or [int(W * (i + 1) / (len(names) + 1)) for i in range(len(names))]
    return [C(n, x) for n, x in zip(names, xs)]

def cast_of(ln):
    if ln["scene"] == "title": return title_cast(ln.get("chars", ["lulu", "titou"]))
    return ln.get("cast") or DEFAULT_CAST.get(ln["scene"], DEFAULT_CAST["garden"])

def render(ep, out):
    tmp = tempfile.mkdtemp(prefix="lulu3d_")
    lines = ep["lines"]
    last = lines[-1]
    if last["scene"] == "title" and "abonn" not in last["text"].lower():
        last["text"] = last["text"].rstrip() + " Abonnez-vous !"
    tl, voice, total = E.build_timeline(ep, tmp)
    wav = os.path.join(tmp, "mix.wav"); E.mix_audio(tl, voice, total, ep, wav)
    pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", "-shortest", out], stdin=subprocess.PIPE)
    # entree en scene : personnage absent de la replique precedente, dans le meme decor
    entered = {}
    for i in range(1, len(tl)):
        if tl[i]["scene"] == tl[i - 1]["scene"] != "title":
            before = {c["n"] for c in cast_of(tl[i - 1])}
            for c in cast_of(tl[i]):
                if c["n"] not in before: entered[(i, c["n"])] = tl[i]["start"] - .3
    for f in range(int(total * FPS)):
        t = f / FPS
        ci = 0
        for i, ln_ in enumerate(tl):
            if t >= ln_["start"] - .2: ci = i
        ln = tl[ci]
        p = min(1.0, max(0.0, (t - ln["start"]) / ln["dur"]))
        speaking = ln["start"] <= t <= ln["start"] + ln["dur"]
        k = int((t - ln["start"]) * FPS)
        mouth = float(ln["env"][k]) if speaking and 0 <= k < len(ln["env"]) else 0.0
        title = ln["scene"] == "title"
        bg = "garden" if title else ln["scene"]
        fr = cached(("bg", bg), lambda: rgba("bg_" + bg)[..., :3].copy()).copy()
        st = ln.get("stage", 0)
        props = [q for q in ln.get("props", []) if st >= q.get("from", 0)]
        def age(q):
            first = next((l for l in tl if l["scene"] == ln["scene"] and any(z["k"] == q["k"] for z in l.get("props", []))
                          and l.get("stage", 0) >= q.get("from", 0)), ln)
            return max(0.0, t - first["start"])
        for q in props:
            if q["k"] == "rainbow": draw_prop(fr, "rainbow", q["x"], q["y"], t, age(q))
        if bg == "garden":
            for i in range(2):
                bx = (t * (60 + 25 * i) + i * 600) % 1400 - 60; by = 170 + i * 80 + math.sin(t * 2.3 + i) * 45; wg = abs(math.sin(t * 11 + i)) * 12 + 4
                col = [(200, 120, 255), (60, 180, 255)][i]
                for sx in (-1, 1): cv2.ellipse(fr, (int(bx + sx * wg * .7), int(by)), (int(wg), 11), sx * 25, 0, 360, col, -1, cv2.LINE_AA)
                cv2.line(fr, (int(bx), int(by - 8)), (int(bx), int(by + 10)), (50, 30, 60), 3, cv2.LINE_AA)
        outro = title and ci == len(tl) - 1
        for c in cast_of(ln):
            enter = min(1.0, (t - entered[(ci, c["n"])]) / 1.0) if (ci, c["n"]) in entered else 1.0
            draw_char(fr, c, t, ln, speaking, mouth, outro or bool(ln.get("confetti")), max(0.0, enter), .84 if title else 1.0)
        for q in props:
            if q["k"] != "rainbow": draw_prop(fr, q["k"], q["x"], q["y"], t, age(q))
        if ln.get("count") and p > .2: big_number(fr, min(ln["count"], 1 + int((p - .2) / (.8 / ln["count"]))))
        if ln.get("confetti") and t >= ln["start"]: confetti(fr, t, ln["start"])
        if not title:       # leger zoom
            z = 1 + .03 * p
            fr = cv2.warpAffine(fr, np.float32([[z, 0, 640 * (1 - z)], [0, z, 560 * (1 - z)]]), (W, H), flags=cv2.INTER_LINEAR)
        if title:
            big = ln.get("title", "Le Monde de Lulu")
            if big == "Le Monde de Lulu": big = ln.get("subtitle", big)
            paste(fr, card(big))
        if speaking and not (title and ci == 0):
            cs = E.chunks(ln["text"], 90)
            tot = sum(len(c) for c in cs); acc = 0
            for c in cs:
                acc += len(c)
                if p <= acc / tot + 1e-6 or c is cs[-1]:
                    paste(fr, overlay(ln["who"], c, bool(ln.get("song")))); break
        pr.stdin.write(fr.tobytes())
    pr.stdin.close()
    if pr.wait(): sys.exit("ffmpeg a echoue")
    shutil.rmtree(tmp, ignore_errors=True)
    return total

if __name__ == "__main__":
    d = render(E.load_episode(sys.argv[1]), sys.argv[2])
    print("duree", round(d, 1))
