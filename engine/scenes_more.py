"""Decors supplementaires + systeme d'accessoires (props) pilote par le JSON de l'episode.

Chaque ligne d'episode peut contenir :
  "scene": "garden" | "beach" | "classroom" | "bedroom" | "kitchen" | "living" | "title"
  "cast":  [{"n":"lulu","x":330,"f":1,"acc":null}, ...]   (sinon distribution par defaut)
  "props": [{"k":"ball","x":640,"y":600,"from":1}, ...]    (visible a partir de "stage" = from)
  "stage": entier croissant dans l'episode (fait apparaitre les props)
"""
import math, random
import cairocffi as cairo
from lulu_engine import *  # noqa
from lulu_engine import scene
from scenes_lulu import char, ease, bounce_in, confetti, big_number, blinkv

# ------------------------------------------------------------ arrieres-plans
def _sky(c, top=(0.52, 0.80, 0.97), bot=(0.80, 0.93, 0.99), h=H):
    g = cairo.LinearGradient(0, 0, 0, h)
    g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(1, *bot)
    c.set_source(g); c.paint()

def _cloud(c, x, y, s=1.0):
    ell(c, x, y, 70 * s, 26 * s, "#FFFFFF"); ell(c, x + 50 * s, y - 14 * s, 46 * s, 26 * s, "#FFFFFF"); ell(c, x - 46 * s, y - 8 * s, 40 * s, 22 * s, "#FFFFFF")

def _tree(c, x, y, s=1.0, col="#5DBB63"):
    rrect(c, x - 18 * s, y - 130 * s, 36 * s, 140 * s, 8, "#9C6B3F")
    ell(c, x, y - 190 * s, 95 * s, 85 * s, col); ell(c, x - 55 * s, y - 150 * s, 60 * s, 52 * s, col); ell(c, x + 55 * s, y - 150 * s, 60 * s, 52 * s, col)
    ell(c, x - 25 * s, y - 215 * s, 20 * s, 14 * s, "#FFFFFF", a=0.18)

def bg_garden():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    _sky(c)
    ell(c, 1120, 110, 52, 52, "#FFD54A")
    for i in range(12):
        a = i * math.pi / 6; c.set_line_width(7); c.set_line_cap(cairo.LINE_CAP_ROUND); fill(c, "#FFD54A")
        c.move_to(1120 + 70 * math.cos(a), 110 + 70 * math.sin(a)); c.line_to(1120 + 88 * math.cos(a), 110 + 88 * math.sin(a)); c.stroke()
    _cloud(c, 220, 120); _cloud(c, 700, 90, 0.8); _cloud(c, 930, 210, 0.6)
    ell(c, 250, 560, 700, 230, "#9BDD83"); ell(c, 1050, 580, 650, 230, "#86D06F")
    _tree(c, 120, 520, 1.2); _tree(c, 1160, 500, 1.0, "#6FC96F")
    rrect(c, 0, 600, W, 120, 0, "#7CC96A")
    for i in range(0, W, 70):
        rrect(c, i, 520, 44, 80, 6, "#FFFFFF", stroke="#E7E3DA", lw=3); poly(c, [(i, 522), (i + 44, 522), (i + 22, 496)], "#FFFFFF")
    rnd = random.Random(5)
    for i in range(30):
        x = rnd.uniform(0, W); y = rnd.uniform(620, 712); col = ["#FF8FB1", "#FFE066", "#FFFFFF", "#B692F6"][i % 4]
        for k in range(5): ell(c, x + 9 * math.cos(k * 1.256), y + 9 * math.sin(k * 1.256), 5.5, 5.5, col)
        ell(c, x, y, 4.5, 4.5, "#FFD54A")
    return s

def bg_beach():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    _sky(c, (0.45, 0.76, 0.98), (0.78, 0.93, 0.99))
    ell(c, 1100, 100, 54, 54, "#FFD54A")
    for i in range(12):
        a = i * math.pi / 6; c.set_line_width(7); c.set_line_cap(cairo.LINE_CAP_ROUND); fill(c, "#FFD54A")
        c.move_to(1100 + 72 * math.cos(a), 100 + 72 * math.sin(a)); c.line_to(1100 + 90 * math.cos(a), 100 + 90 * math.sin(a)); c.stroke()
    _cloud(c, 260, 110); _cloud(c, 760, 150, 0.7)
    rrect(c, 0, 300, W, 150, 0, "#3FA9E8"); rrect(c, 0, 300, W, 40, 0, "#6CC3F2")
    rrect(c, 0, 440, W, 280, 0, "#F5D58E")
    ell(c, 640, 452, 760, 26, "#FFFFFF", a=0.7)
    for i in range(18):
        x = (i * 211) % W; y = 520 + (i * 67) % 180; ell(c, x, y, 4, 3, "#E6BB6A")
    return s

def bg_classroom():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    rrect(c, 0, 0, W, H, 0, "#D8EFDD"); rrect(c, 0, 520, W, 200, 0, "#D9B38A"); rrect(c, 0, 512, W, 12, 0, "#BB9468")
    rrect(c, 340, 60, 600, 300, 18, "#C9904F"); rrect(c, 356, 76, 568, 268, 10, "#2F5B45")
    rrect(c, 356, 330, 568, 12, 4, "#E8D2A8")
    sky_w(c, 60, 80, 220, 190)
    ell(c, 1100, 120, 42, 42, "#FFFFFF", stroke="#E9B44C", lw=7)
    c.set_line_width(4); fill(c, "#3A3A4A"); c.move_to(1100, 120); c.line_to(1100, 98); c.stroke(); c.move_to(1100, 120); c.line_to(1116, 126); c.stroke()
    rrect(c, 1020, 250, 200, 220, 8, "#C98F5E")
    for i in range(3):
        rrect(c, 1032, 262 + i * 70, 176, 56, 6, ["#F58FAE", "#6EC1F2", "#FFD36E"][i])
    return s

def sky_w(c, x, y, w, h):
    from lulu_engine import sky_window
    sky_window(c, x, y, w, h)

def bg_bedroom():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    _sky(c, (0.10, 0.12, 0.30), (0.25, 0.22, 0.48))
    rrect(c, 0, 0, W, H, 0, "#2E2C5E", a=0.0)
    rnd = random.Random(2)
    rrect(c, 0, 520, W, 200, 0, "#5B4A7E"); rrect(c, 0, 512, W, 12, 0, "#4A3B69")
    for i in range(40):
        x = rnd.uniform(0, W); y = rnd.uniform(0, 330); ell(c, x, y, 2.2, 2.2, "#FFF6C0")
    ell(c, 980, 150, 80, 80, "#FFF1A8"); ell(c, 1010, 130, 72, 72, "#2A2960")
    rrect(c, 700, 330, 450, 200, 20, "#7C6BBE"); rrect(c, 680, 380, 70, 150, 12, "#9A8AD8")
    rrect(c, 700, 330, 450, 50, 20, "#FFFFFF", a=0.9)
    rrect(c, 700, 395, 450, 130, 12, "#B7A7F0");
    for i in range(6): ell(c, 760 + i * 70, 430 + (i % 2) * 40, 10, 10, "#FFE066", a=0.8)
    ell(c, 220, 130, 26, 26, "#FFE066", a=0.0)
    return s

BGS = {"garden": bg_garden, "beach": bg_beach, "classroom": bg_classroom, "bedroom": bg_bedroom}

# ------------------------------------------------------------------ props
def prop(ctx, k, x, y, t, p, stage_age):
    if k == "ball":
        yy = y - 80 * abs(math.sin(t * 3.2))
        ell(ctx, x, yy, 32, 32, "#FF6F91"); ctx.save(); ctx.translate(x, yy); ctx.rotate(t * 3)
        poly(ctx, [(0, 0), (30, -10), (22, -24)], "#FFFFFF"); poly(ctx, [(0, 0), (-30, 10), (-22, 24)], "#FFC75F"); ctx.restore()
        ell(ctx, x, y + 34, 30, 7, "#000000", a=0.12)
    elif k == "flower":
        h = 90 * ease(stage_age / 1.0)
        ctx.set_line_width(7); fill(ctx, "#4CAF50"); ctx.move_to(x, y); ctx.line_to(x, y - h); ctx.stroke()
        if h > 70:
            for i in range(6): ell(ctx, x + 22 * math.cos(i * 1.047), y - h + 22 * math.sin(i * 1.047), 14, 14, "#FF8FB1")
            ell(ctx, x, y - h, 12, 12, "#FFD54A")
    elif k == "sandcastle":
        rrect(ctx, x - 70, y - 50, 140, 50, 6, "#E8C47A"); rrect(ctx, x - 70, y - 90, 40, 42, 4, "#E8C47A"); rrect(ctx, x + 30, y - 90, 40, 42, 4, "#E8C47A")
        rrect(ctx, x - 24, y - 110, 48, 62, 4, "#EBCB86"); poly(ctx, [(x, y - 160), (x + 4, y - 128), (x + 34, y - 134)], "#F2557A")
        rrect(ctx, x - 1, y - 160, 3, 52, 1, "#8A6A3B"); rrect(ctx, x - 14, y - 40, 28, 40, 14, "#C9A25C")
    elif k == "bird":
        bx = x + 160 * math.sin(t * 0.9); by = y + 28 * math.sin(t * 2.1)
        flap = math.sin(t * 14)
        ell(ctx, bx, by, 26, 19, "#5BB8F5"); ell(ctx, bx + 22, by - 6, 14, 13, "#5BB8F5")
        poly(ctx, [(bx + 34, by - 7), (bx + 48, by - 3), (bx + 34, by)], "#FFB020"); ell(ctx, bx + 26, by - 9, 3, 3, "#2E2233")
        ell(ctx, bx - 4, by - 8 - 14 * flap, 22, 9 + 6 * abs(flap), "#3C9DE0", rot=-0.4 * flap)
    elif k == "butterfly":
        bx = x + 120 * math.sin(t * 0.7); by = y + 40 * math.sin(t * 1.9); f = abs(math.sin(t * 9)) * 0.7 + 0.3
        for s_ in (-1, 1):
            ell(ctx, bx + s_ * 12 * f, by - 6, 15 * f, 20, "#FFAA5C"); ell(ctx, bx + s_ * 10 * f, by + 10, 11 * f, 14, "#F58FAE")
        rrect(ctx, bx - 2, by - 16, 4, 34, 2, "#5A3A2A")
    elif k == "star":
        for i in range(7):
            ph = (t * 0.8 + i / 7) % 1
            sparkle(ctx, x + (i - 3) * 70 + 20 * math.sin(i * 3), y + 40 * math.sin(i * 2 + t), 8 + 9 * math.sin(math.pi * ph), "#FFE066", 0.3 + 0.7 * math.sin(math.pi * ph))
    elif k == "heart":
        for i in range(5):
            ph = (t * 0.5 + i / 5) % 1
            hx = x + 30 * math.sin(i * 5 + t); hy = y - 160 * ph; r = 11 + 4 * i % 3
            ell(ctx, hx - r * 0.5, hy, r * 0.6, r * 0.6, "#FF6F91", a=1 - ph); ell(ctx, hx + r * 0.5, hy, r * 0.6, r * 0.6, "#FF6F91", a=1 - ph)
            poly(ctx, [(hx - r * 1.05, hy + r * 0.2), (hx + r * 1.05, hy + r * 0.2), (hx, hy + r * 1.3)], "#FF6F91", 1 - ph)
    elif k == "rainbow":
        q = ease(stage_age / 1.5)
        cols = ["#FF6F91", "#FFA45C", "#FFE066", "#7BD389", "#6EC1F2", "#B692F6"]
        ctx.set_line_cap(cairo.LINE_CAP_BUTT)
        for i, col in enumerate(cols):
            ctx.new_path(); ctx.arc(x, y, 300 - i * 24, math.pi, math.pi + math.pi * q); fill(ctx, col); ctx.set_line_width(26); ctx.stroke()
    elif k == "book":
        rrect(ctx, x - 50, y - 12, 100, 14, 3, "#6EC1F2"); rrect(ctx, x - 46, y - 26, 92, 14, 3, "#F58FAE"); rrect(ctx, x - 42, y - 40, 84, 14, 3, "#FFD36E")
    elif k == "crab":
        cx = x + 60 * math.sin(t * 1.3)
        ell(ctx, cx, y, 32, 20, "#F2653F")
        for s_ in (-1, 1):
            ell(ctx, cx + s_ * 40, y - 14 - 6 * math.sin(t * 5), 12, 10, "#F2653F"); ell(ctx, cx + s_ * 14, y - 22, 5, 7, "#FFFFFF"); ell(ctx, cx + s_ * 14, y - 22, 2.2, 3, "#2E2233")
            for j in range(3): rrect(ctx, cx + s_ * (18 + j * 6), y + 12, 4, 14, 2, "#D9522E")
    elif k == "shell":
        ell(ctx, x, y, 22, 16, "#FFD9E6", stroke="#F2A8C2", lw=3)
        for j in range(-2, 3):
            ctx.set_line_width(2); fill(ctx, "#F2A8C2"); ctx.move_to(x, y + 14); ctx.line_to(x + j * 9, y - 12); ctx.stroke()
    elif k == "fish":
        fx = x + 80 * math.sin(t * 1.1); ell(ctx, fx, y + 10 * math.sin(t * 3), 28, 16, "#FFB020"); poly(ctx, [(fx - 24, y + 10 * math.sin(t * 3)), (fx - 44, y - 12 + 10 * math.sin(t * 3)), (fx - 44, y + 12 + 10 * math.sin(t * 3))], "#FF8A00")
        ell(ctx, fx + 14, y - 4 + 10 * math.sin(t * 3), 3.5, 3.5, "#2E2233")
    elif k == "balloon":
        by = y - 20 * math.sin(t * 1.4 + x)
        ctx.set_line_width(2.5); fill(ctx, "#8A7A6A"); ctx.move_to(x, by + 52); ctx.curve_to(x - 8, by + 120, x + 8, by + 180, x, by + 240); ctx.stroke()
        ell(ctx, x, by, 40, 50, ["#FF6F91", "#6EC1F2", "#FFC75F", "#7BD389"][int(x) % 4])
    elif k == "moon":
        pass
    elif k == "umbrella":
        poly(ctx, [(x - 120, y - 120), (x + 120, y - 120), (x, y - 200)], "#F2557A")
        for i in range(3): poly(ctx, [(x - 120 + i * 80, y - 120), (x - 120 + (i + 1) * 80, y - 120), (x - 80 + i * 80, y - 160)], "#FFFFFF")
        rrect(ctx, x - 4, y - 200, 8, 200, 3, "#9C6B3F")
    elif k == "snow":
        pass

def make_generic(name):
    def fn(ctx, cache, t, ln, p, speaking, mouth, tl, ci):
        if name not in cache: cache[name] = BGS[name]()
        ctx.set_source_surface(cache[name], 0, 0); ctx.paint()
        st = ln.get("stage", 0)
        if name == "beach":
            for k in range(3):
                x0 = -200 + k * 520 + 30 * math.sin(t * 0.9 + k)
                ctx.new_path(); ctx.move_to(x0, 372)
                for i in range(0, 640, 40):
                    ctx.curve_to(x0 + i + 10, 360 + 6 * math.sin(t * 1.5 + i), x0 + i + 30, 360 + 6 * math.sin(t * 1.5 + i + 1), x0 + i + 40, 372)
                fill(ctx, "#FFFFFF", 0.55); ctx.set_line_width(4); ctx.stroke()
        if name == "bedroom":
            for i in range(10):
                sparkle(ctx, 80 + i * 120, 60 + (i * 41) % 230, 5 + 4 * math.sin(t * 2 + i), "#FFF6C0", 0.5 + 0.5 * math.sin(t * 1.5 + i))
        age0 = {}
        for pr in ln.get("props", []):
            if st >= pr.get("from", 0):
                first = next((l for l in tl if l.get("stage", 0) >= pr.get("from", 0)), tl[0])
                age = max(0.0, t - first["start"])
                prop(ctx, pr["k"], pr["x"], pr["y"], t, p, age)
        cast = ln.get("cast") or DEFAULT_CAST.get(name, [])
        for c_ in cast:
            char(ctx, c_["n"], c_["x"], ln, speaking, mouth, t, (sum(map(ord, c_["n"])) % 7) / 7, c_.get("f", 1),
                 accessory=c_.get("acc"), wave=bool(c_.get("wave")) and speaking, y=c_.get("y", 676), sc=c_.get("s", 1.25))
        if ln.get("count") and p > 0.2:
            n = min(ln["count"], 1 + int((p - 0.2) / (0.8 / ln["count"])))
            big_number(ctx, n, 1140, 190)
        if ln.get("confetti"):
            confetti(ctx, t, ln["start"])
    return fn

DEFAULT_CAST = {
    "garden": [{"n": "lulu", "x": 340, "f": 1}, {"n": "titou", "x": 900, "f": -1}],
    "beach": [{"n": "lulu", "x": 340, "f": 1, "y": 690}, {"n": "titou", "x": 900, "f": -1, "y": 690}],
    "classroom": [{"n": "lulu", "x": 260, "f": 1, "s": 1.1, "y": 690}, {"n": "titou", "x": 520, "f": 1, "s": 1.1, "y": 690}, {"n": "prof", "x": 1000, "f": -1, "acc": "glasses", "y": 690}],
    "bedroom": [{"n": "lulu", "x": 330, "f": 1, "y": 690}, {"n": "maman", "x": 560, "f": 1, "y": 690}],
}
for _n in BGS:
    scene(_n)(make_generic(_n))
