"""Decors et scenes de « Le Monde de Lulu ». Chaque scene = fonction(ctx, cache, t, ln, p, speaking, mouth, tl, ci)."""
import math, random
import cairocffi as cairo
from lulu_engine import *  # noqa
from lulu_engine import scene, bg_kitchen, bg_living

FLOOR = 676

def blinkv(t, phase):
    x = ((t + phase * 3.1) % 3.4)
    return max(0.0, 1 - abs(x - 0.12) / 0.09)

def char(ctx, name, x, ln, speaking, mouth, t, phase=0.0, facing=1, sc=1.25, accessory=None, y=FLOOR, wave=False, walking=False):
    is_sp = speaking and ln["who"] == name
    song = bool(ln.get("song")) and speaking
    bob = 4 * math.sin(2 * math.pi * (t * 0.7 + phase))
    rot = 0.02 * math.sin(t * 1.6 + phase * 6)
    aL = 0.14 + 0.04 * math.sin(t * 1.3 + phase * 4); aR = 0.14 + 0.04 * math.sin(t * 1.1 + phase * 5)
    if song:
        bob = -11 * abs(math.sin(t * 6.4 + phase * 2)); rot = 0.07 * math.sin(t * 6.4 + phase * 2)
        aL = 0.9 + 0.5 * math.sin(t * 6.4 + phase * 2); aR = 0.9 - 0.5 * math.sin(t * 6.4 + phase * 2)
    elif is_sp:
        bob -= 6 * mouth
        aR = 0.55 + 0.35 * math.sin(t * 7 + phase * 3); aL = 0.2 + 0.1 * math.sin(t * 5)
    if wave:
        aR = 2.3 + 0.4 * math.sin(t * 9); bob = -5 * abs(math.sin(t * 4))
    if walking:
        bob = -9 * abs(math.sin(t * 9)); rot = 0.05 * math.sin(t * 9)
        aL = 0.5 * math.sin(t * 9); aR = -0.5 * math.sin(t * 9) + 0.3
    bunny(ctx, x, y, sc, name, facing=facing, mouth=mouth if is_sp else 0.0, blink=blinkv(t, phase),
          armL=aL, armR=aR, bob=bob, accessory=accessory, rot=rot)

def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

def bounce_in(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3 * math.cos(x * 9) if x < 1 else 1.0

def big_number(ctx, n, x, y, col="#FF6F91"):
    ell(ctx, x, y, 62, 62, "#FFFFFF", stroke=col, lw=8)
    font_set(ctx, True, 84, "Poppins")
    e = ctx.text_extents(str(n)); fill(ctx, col)
    ctx.move_to(x - e[4] / 2 - e[0], y + 30); ctx.show_text(str(n))

def confetti(ctx, t, t0, n=70):
    rnd = random.Random(7)
    cols = ["#FF6F91", "#FFC75F", "#7BD389", "#6EC1F2", "#B692F6"]
    for i in range(n):
        x0 = rnd.uniform(0, W); v = rnd.uniform(90, 200); ph = rnd.uniform(0, 6); sz = rnd.uniform(7, 13); col = cols[i % 5]
        tt = max(0.0, t - t0 - rnd.uniform(0, 1.2))
        if t < t0: continue
        y = -20 + v * tt
        if y > H + 20: y = (y % (H + 40)) - 20
        x = x0 + 30 * math.sin(tt * 2 + ph)
        ctx.save(); ctx.translate(x, y); ctx.rotate(tt * 4 + ph)
        rrect(ctx, -sz / 2, -sz / 4, sz, sz / 2, 2, col); ctx.restore()

# ------------------------------------------------------------------ cuisine
@scene("kitchen")
def kitchen(ctx, cache, t, ln, p, speaking, mouth, tl, ci):
    if "kitchen" not in cache: cache["kitchen"] = bg_kitchen()
    ctx.set_source_surface(cache["kitchen"], 0, 0); ctx.paint()
    st = ln.get("stage", 0)
    bx, by = 560, 384
    # four
    glow = 0.0; cake_in = 0.0
    if st == 5: glow = ease(p)
    if st >= 6: glow = 1.0
    if st >= 5 and (st > 5 or p > 0.7): cake_in = 1.0
    draw_oven(ctx, 1030, 290, glow, cake_in, t)
    # bol
    bowl_col = None
    if st >= 2 and st < 5: bowl_col = "#FFD86B"
    if st == 3 or st == 4: bowl_col = "#FFE79A"
    if st == 4: bowl_col = "#FFF0BD"
    if st < 5 or (st == 5 and p < 0.0):
        draw_bowl(ctx, bx, by, bowl_col, swirl=1.0 if st == 4 else 0.0, t=t)
    else:
        draw_bowl(ctx, bx, by, None)
    # oeufs
    if st == 1:
        for i in range(3):
            q = (p * 3 - i) / 0.6
            if q > 0:
                k = bounce_in(q)
                draw_egg(ctx, 650 + i * 46, 336 - 14 * (1 - k) * 0 + (1 - k) * -40, 1.0)
    if st == 1 and p > 0.88:
        ell(ctx, bx, by - 38, 60, 12, "#FFD86B")
    # farine
    if st == 2:
        rrect(ctx, 660, 262, 96, 120, 12, "#FFFFFF", stroke="#E3D9C6", lw=3)
        font_set(ctx, True, 22, "Poppins"); fill(ctx, "#D98A3D"); ctx.move_to(672, 330); ctx.show_text("Farine")
        poly(ctx, [(664, 262), (752, 262), (708, 238)], "#F2E9D8")
        ctx.save(); ctx.translate(708, 262); ctx.rotate(-0.0)
        ctx.restore()
        puffs(ctx, bx, by - 130, p, n=9, spread=70)
    # sucre
    if st == 3:
        rrect(ctx, 668, 280, 80, 100, 14, "#BFE6FF", a=0.85, stroke="#8CC8EE", lw=3)
        rrect(ctx, 664, 262, 88, 22, 8, "#F58FAE")
        font_set(ctx, True, 20, "Poppins"); fill(ctx, "#2F7FD0"); ctx.move_to(680, 338); ctx.show_text("Sucre")
        for i in range(8):
            ph = (p * 2.5 + i / 8) % 1
            sparkle(ctx, bx - 40 + i * 12, by - 140 + 90 * ph, 8, "#FFFFFF" if i % 2 else "#FFE066", 1 - ph * 0.7)
    # fouet
    if st == 4:
        whisk(ctx, bx + 10, by - 30, t)
    # moule vers le four
    if st == 5 and p < 0.75:
        q = ease(p / 0.75)
        px = bx + (1090 - bx) * q; py = by - 50 - 90 * math.sin(math.pi * q)
        rrect(ctx, px - 50, py, 100, 40, 10, "#B7BCC8"); rrect(ctx, px - 42, py - 8, 84, 18, 8, "#FFF0BD")
    # compteur
    if st == 6 and p > 0.3:
        n = min(5, 1 + int((p - 0.3) / 0.14))
        big_number(ctx, n, 1140, 190, "#FF6F91")
    # personnages
    char(ctx, "lulu", 300, ln, speaking, mouth, t, 0.0, 1, accessory=None, wave=(ln.get("wave") and speaking))
    char(ctx, "maman", 830, ln, speaking, mouth, t, 0.35, -1, accessory="apron")

# --------------------------------------------------------------- salon / fete
@scene("living")
def living(ctx, cache, t, ln, p, speaking, mouth, tl, ci):
    if "living" not in cache: cache["living"] = bg_living()
    ctx.set_source_surface(cache["living"], 0, 0); ctx.paint()
    st = ln.get("stage", 0)
    # ballons
    for i, (bx_, col) in enumerate([(90, "#FF6F91"), (150, "#6EC1F2"), (1130, "#FFC75F"), (1195, "#7BD389")]):
        by_ = 330 + 12 * math.sin(t * 1.4 + i)
        ctx.set_line_width(2.5); fill(ctx, "#8A7A6A"); ctx.move_to(bx_, by_ + 52); ctx.curve_to(bx_ - 8, by_ + 150, bx_ + 8, by_ + 230, bx_, 560); ctx.stroke()
        ell(ctx, bx_, by_, 40, 50, col); ell(ctx, bx_ - 13, by_ - 17, 9, 13, "#FFFFFF", a=0.45, rot=0.5)
        poly(ctx, [(bx_, by_ + 50), (bx_ - 8, by_ + 62), (bx_ + 8, by_ + 62)], col)
    # table
    rrect(ctx, 520, 540, 360, 18, 8, "#FFFFFF", stroke="#E3E3EE", lw=3)
    for i in range(9):
        ell(ctx, 538 + i * 40, 562, 20, 16, "#FFFFFF", stroke="#E3E3EE", lw=2)
    rrect(ctx, 530, 556, 340, 6, 0, "#FFFFFF")
    # gateau ou cloche
    cakey = 540
    if st < 2:
        ctx.save(); ctx.translate(700, cakey)
        ell(ctx, 0, -50, 130, 100, "#F7C0D3"); rrect(ctx, -140, -50, 280, 50, 0, "#F7C0D3"); ell(ctx, 0, -150, 12, 12, "#FFFFFF")
        ell(ctx, -40, -90, 22, 12, "#FFFFFF", a=0.45, rot=-0.5)
        ctx.restore()
    else:
        lift = 0.0
        if st == 2: lift = ease(p / 0.3)
        if st == 2 and p < 0.3:
            ctx.save(); ctx.translate(700, cakey - 380 * lift); ctx.set_source_rgba(0, 0, 0, 0)
            ell(ctx, 0, -50, 130, 100, "#F7C0D3", a=1 - lift); ell(ctx, 0, -150, 12, 12, "#FFFFFF", a=1 - lift)
            ctx.restore()
        lit = not (st >= 4 and p > 0.45)
        draw_cake(ctx, 700, cakey, t, candles=True, lit=lit, sc=0.9)
        if st >= 4 and p > 0.45:
            for i, cx in enumerate((-40, 0, 40)):
                for k in range(3):
                    ph = ((p - 0.45) * 1.6 + k * 0.25) % 1
                    ell(ctx, 700 + cx * 0.9 + 10 * math.sin(ph * 6 + k), 340 - 70 * ph, 6 + 9 * ph, 6 + 9 * ph, "#C9C9D4", a=0.5 * (1 - ph))
        if st == 3:
            for i in range(10):
                ph = (t * 1.2 + i / 10) % 1
                sparkle(ctx, 560 + (i * 53) % 280, 330 - 20 * ph + (i % 3) * 30, 10 * (1 - ph) + 3, "#FFE066", 1 - ph)
    if st >= 2:
        confetti(ctx, t, ln["start"] if st == 2 else ln["start"] - 5)
    # personnages
    ac = "hat" if st >= 3 else None
    char(ctx, "maman", 170, ln, speaking, mouth, t, 0.35, 1, accessory="hat" if st >= 3 else "apron")
    char(ctx, "lulu", 400, ln, speaking, mouth, t, 0.0, 1, accessory=ac)
    if st >= 1:
        if st == 1:
            q = ease(p / 0.45); tx = 1500 + (1020 - 1500) * q; walking = p < 0.45
        else:
            tx = 1020; walking = False
        char(ctx, "titou", tx, ln, speaking, mouth, t, 0.7, -1, accessory="hat" if st >= 2 else None, walking=walking)

# ----------------------------------------------------------- titre / fin
@scene("title")
def title(ctx, cache, t, ln, p, speaking, mouth, tl, ci):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, 0.52, 0.80, 0.97); g.add_color_stop_rgb(0.65, 0.78, 0.92, 0.99); g.add_color_stop_rgb(1, 0.78, 0.92, 0.99)
    ctx.set_source(g); ctx.paint()
    ell(ctx, 1110, 110, 52, 52, "#FFD54A");
    for i in range(12):
        a = i * math.pi / 6 + t * 0.3
        ctx.set_line_width(7); ctx.set_line_cap(cairo.LINE_CAP_ROUND); fill(ctx, "#FFD54A")
        ctx.move_to(1110 + 70 * math.cos(a), 110 + 70 * math.sin(a)); ctx.line_to(1110 + 88 * math.cos(a), 110 + 88 * math.sin(a)); ctx.stroke()
    for cx, cy, s in ((200, 120, 1.0), (700, 90, 0.8), (930, 200, 0.6)):
        cx2 = cx + 22 * math.sin(t * 0.4 + cx)
        ell(ctx, cx2, cy, 70 * s, 26 * s, "#FFFFFF"); ell(ctx, cx2 + 50 * s, cy - 14 * s, 46 * s, 26 * s, "#FFFFFF"); ell(ctx, cx2 - 46 * s, cy - 8 * s, 40 * s, 22 * s, "#FFFFFF")
    ell(ctx, 300, 760, 700, 250, "#8FD97D"); ell(ctx, 1000, 780, 700, 260, "#7BCB6B")
    for i in range(14):
        x = (i * 97) % W; y = 600 + (i * 53) % 90
        for k in range(5): ell(ctx, x + 10 * math.cos(k * 1.256), y + 10 * math.sin(k * 1.256), 6, 6, ["#FFFFFF", "#FFC1D6", "#FFE066"][i % 3])
        ell(ctx, x, y, 5, 5, "#FFD54A")
    # titre
    y0 = 70 + 8 * math.sin(t * 2)
    rrect(ctx, 250, y0, 780, 120, 40, "#FFFFFF", a=0.9, stroke="#F58FAE", lw=8)
    font_set(ctx, True, 66, "Poppins"); e = ctx.text_extents(ln.get("title", "Le Monde de Lulu"))
    fill(ctx, "#E5578B"); ctx.move_to(W / 2 - e[4] / 2 - e[0], y0 + 82); ctx.show_text(ln.get("title", "Le Monde de Lulu"))
    if ln.get("subtitle"):
        font_set(ctx, True, 38, "Poppins"); e = ctx.text_extents(ln["subtitle"])
        rrect(ctx, W / 2 - e[4] / 2 - 30, 215, e[4] + 60, 62, 31, "#2F7FD0", stroke="#FFFFFF", lw=4)
        fill(ctx, "#FFFFFF"); ctx.move_to(W / 2 - e[4] / 2 - e[0], 258); ctx.show_text(ln["subtitle"])
    names = ln.get("chars", ["lulu"])
    xs = {1: [640], 2: [480, 800], 3: [330, 640, 950]}[len(names)]
    for nm, x in zip(names, xs):
        char(ctx, nm, x, ln, speaking, mouth, t, (sum(map(ord, nm)) % 7) / 7, 1 if x <= 640 else -1, sc=1.35, y=690, wave=True)
