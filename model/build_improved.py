"""Pictures of the improved MADANG: HBM turned over, a second water plate under it, power and signals from a frame.
Same box model and ray caster as build_model.py. Concept only, NOT to scale.   Run: python3 build_improved.py [--draft] [numbers]"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
import build_model as M
from build_model import callout, arrow, note, font, INK, view, cut_half, cut_quarter, DRAFT
M.OUT = OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "images")
M.COL.update(basedie=(0.80, 0.55, 0.78), sigcol=(0.42, 0.72, 0.66), frame=(0.36, 0.42, 0.46), duct=(0.62, 0.72, 0.80), warm=(0.86, 0.45, 0.42), lid=(0.70, 0.81, 0.90))
W = 1600
XS = np.linspace(-20, 20, 11)                                   # five inlet and five outlet ducts side by side

def build(new=True):
    B = []
    def box(layer, mat, x0, x1, y0, y1, z0, z1, k=0): B.append((layer, mat, (x0, y0, z0), (x1, y1, z1), k))
    cells = [(12 * i, 12 * j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    def rect_ring(layer, mat, r0, r1, z0, z1):
        for s in (-1, 1): a, b = sorted((s * r0, s * r1)); box(layer, mat, a, b, -r1, r1, z0, z1); box(layer, mat, -r0, r0, a, b, z0, z1)
    # frame that brings power (x sides) and signals (y sides); its middle is open for the lower plate
    rect_ring("frame", "frame", 19.2, 27, 0, 2.); rect_ring("frame", "interposer", 19.2, 24, 2., 2.6)
    for s in (-1, 1): a, b = sorted((s * 24.4, s * 26.4)); box("frame", "rail", a, b, -20, 20, 2, 3.6)
    # lower water plate, 3 of 5 l/min go to the upper one and 2 here
    cooler(box, "low", 18.6, 1.6, -1)
    for cx, cy in cells:                                        # HBM turned over: DRAM below, base die on top
        for k in range(7): z = 2.75 + k * .62; box("hbm", "hbm" if k % 2 else "hbm2", cx - 5.5, cx + 5.5, cy - 5.5, cy + 5.5, z, z + .56)
        box("hbm", "basedie", cx - 5.5, cx + 5.5, cy - 5.5, cy + 5.5, 7.1, 7.75)
    for s in (-1, 1):
        a, b = sorted((s * 19.6, s * 21.))
        for t in np.arange(-18, 18.1, 3): box("cols", "column", a, b, t - .6, t + .6, 2.6, 7.9)
        for t in np.arange(-18, 18.1, 1.2): box("cols", "sigcol", t - .3, t + .3, a + .3, a + .9, 2.6, 7.9); box("cols", "sigcol", t - .3, t + .3, b - .5, b + .1, 2.6, 7.9)
    f = lambda s, p, q: sorted((s * p, s * q))
    for sx in (-1, 1):
        for sy in (-1, 1): box("sram", "sram", *f(sx, .15, 21.8), *f(sy, .15, 21.8), 7.9, 9.3); box("sram", "seat", *f(sx, .15, 5.5), *f(sy, .15, 5.5), 9.3, 9.45)
    for cx, cy in cells:
        if (cx, cy) != (0, 0): box("core", "core", cx - 5.5, cx + 5.5, cy - 5.5, cy + 5.5, 9.45, 11.2)
    box("top", "cooler", -5.4, 5.4, -5.4, 5.4, 9.45, 11.2)      # the post: a step etched in the same piece
    cooler(box, "top", 21, 11.2, 1)
    return B

def cooler(box, layer, r, z, up):
    """fine channel plate (part 16) + duct layer (part 17) + lid with ports; up = -1 hangs downwards"""
    q = lambda a, b: sorted((z + up * a, z + up * b))
    c = lambda m, x0, x1, y0, y1, a, b, l=layer: box(l, m, x0, x1, y0, y1, *q(a, b))
    c("cooler", -r, r, -r, r, 0, .8); n = 71; e = np.linspace(-r + .5, r - .5, n + 1)
    c("cooler", -r, r, -r, -r + 1.2, .8, 1.9); c("cooler", -r, r, r - 1.2, r, .8, 1.9)
    c("cooler", -r, -r + .5, -r + 1.2, r - 1.2, .8, 1.9); c("cooler", r - .5, r, -r + 1.2, r - 1.2, .8, 1.9)
    # real channels are 0.05 mm wide and run across; drawn as grooves seen end-on along x
    for i in range(n): c("water" if i % 2 else "cooler", e[i], e[i + 1], -r + 1.2, r - 1.2, .8, 1.9)
    d = layer + "duct"; g = np.linspace(-r + .6, r - .6, 11)
    for i in range(10):
        c("water" if i % 2 == 0 else "warm", g[i] + .35, g[i + 1] - .35, -r + 1.2, r - 1.2, 1.9, 4.1, d)
    for x in g: c("lid", x - .35, x + .35, -r + 1.2, r - 1.2, 1.9, 4.1, d)
    for a, b in ((-r, -r + 1.2), (r - 1.2, r)): c("lid", -r, r, a, b, 1.9, 4.1, d)
    for a, b in ((-r, g[0] - .35), (g[-1] + .35, r)): c("lid", a, b, -r + 1.2, r - 1.2, 1.9, 4.1, d)
    c("lid", -r, r, -r, r, 4.1, 4.9, d)
    for (x, y), m in (((-r * .62, -r * .76), "water"), ((r * .62, r * .76), "warm")):
        z0, z1 = q(4.9, 7.6); box(d, "lid", x - 3, x + 3, y - 3, y + 3, z0, z1, 1); z0, z1 = q(5., 7.7); box(d, m, x - 2.1, x + 2.1, y - 2.1, y + 2.1, z0, z1, 1)

LIFT = dict(lowduct=-19, low=-10, frame=0, cols=11, hbm=11, sram=23, core=33, top=43, topduct=51)
def explode(B): return [(l, m, (*a[:2], a[2] + LIFT[l]), (*b[:2], b[2] + LIFT[l]), k) for l, m, a, b, k in B]
RED, BLUE, AMB, GRN = (206, 38, 30), (8, 60, 150), (190, 116, 0), (20, 120, 70)
def save(im, name): M.save(im, name)
def section_new(H=1180, y=1, zc=6.5, labels=True, scale=.0375, w=W):
    im, P = view(cut_half(build(), y), -90, 8, w, H, (0, 0, zc), scale); d = ImageDraw.Draw(im); p = lambda x, z: P((x, y, z))
    for x in (-10, 10): arrow(d, [p(x, 10.2), p(x, 12.3)], RED, 15)
    arrow(d, [p(0, 8.6), p(0, 11.6)], BLUE, 14)
    for x in (-13.5, 0, 13.5): arrow(d, [p(x, 5.2), p(x, .9)], BLUE, 14)
    for x in (-9.4, 9.4): arrow(d, [p(x, 7.4), p(x, 9.7)], GRN, 8)                       # data straight up
    for s in (-1, 1):
        arrow(d, [p(s * 28.5, 2.95), p(s * 20.3, 2.95), p(s * 20.3, 8.6), p(s * 16.4, 8.6), p(s * 16.4, 9.8)], AMB, 9)
        arrow(d, [p(s * 18.2, 8.6), p(s * 14.6, 8.6), p(s * 14.6, 7.3)], AMB, 6)                     # HBM power, down from the tier
    return im, d, p

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); B = build(); only = [a for a in sys.argv[1:] if a.isdigit()]; want = lambda n: not only or str(n) in only
    if want(1):
        H = 1150; im, P = view(B, -58, 28, W, H, (0, 0, 7), .0515); d = ImageDraw.Draw(im)
        for n, at, q in ((1, (110, 330), (-20, -8, 16.1)), (9, (330, 90), (-14.5, -18, 18.8)), (9, (1330, 100), (13.5, 17, 18.8)), (17, (90, 480), (-14, -21, 14.2)), (3, (90, 640), (-20, -21.8, 8.6)),
                         (18, (420, 1070), (-9, -21, 5)), (6, (1500, 640), (21, 6, 5.5)), (7, (1500, 790), (26.4, -2, 3)), (15, (1000, 1090), (10, -27, 1))): callout(d, n, at, P(q))
        note(d, W, H); save(im, "imp-01-assembled.png")
    if want(2):
        E = cut_quarter(explode(B), .5, 1, keep=("frame", "hbm", "cols", "sram", "core")); H = 2350
        im, P = view(E, -48, 24, W, H, (0, 0, 25), .0445); d = ImageDraw.Draw(im); L = LIFT
        for n, at, q in ((9, (150, 110), (-14, -18, 18.8 + 51)), (17, (90, 330), (-12, -21, 14.2 + 51)), (1, (90, 560), (-14, -21, 11.6 + 43)), (1, (1510, 560), (4, 1, 10.4 + 43)), (2, (1510, 790), (17.5, -8, 44)),
                         (4, (90, 880), (-3.5, -4.5, 32.45)), (3, (1510, 990), (21.8, -8, 31.6)), (19, (90, 1190), (-10, -17.5, 18.4)), (5, (90, 1330), (-14, -17.5, 15)), (6, (1510, 1200), (21, 6, 17)), (18, (560, 1560), (2, -21, 15)),
                         (7, (1510, 1500), (26.4, 0, 3)), (15, (1510, 1660), (27, -12, 1)), (16, (90, 1840), (-14, -18.6, -9)), (17, (90, 2080), (-14, -18.6, -20.7)), (9, (420, 2260), (-11.5, -16, -23)))  : callout(d, n, at, P(q))
        note(d, W, H); save(im, "imp-02-exploded.png")
    if want(3):
        H = 1180; im, d, p = section_new(H)
        lo, hi = p(0, -6.3)[1], 70
        for n, at, q in ((9, (1430, 80), (13, 17.5)), (17, (330, hi), (-16, 14.4)), (1, (80, p(0, 12.6)[1]), (-20, 11.7)), (2, (80, p(0, 10.5)[1]), (-16.8, 10.3)), (3, (80, p(0, 8.4)[1]), (-21.4, 8.7)),
                         (4, (640, hi), (-3.6, 9.4)), (19, (1000, hi), (4, 7.4)), (5, (1520, p(0, 11.6)[1]), (17, 4.2)), (6, (1520, p(0, 7.)[1]), (20.8, 6)), (7, (1440, lo), (25.6, 2.4)), (15, (250, lo), (-23, 1)), (16, (640, lo), (-7, .3)), (17, (1000, lo), (8, -1.6))):
            callout(d, n, at, p(*q))
        note(d, W, H); save(im, "imp-03-section.png")
    if want(4):                                                                         # old and new, same scale, one above the other
        w, h = W, 760; im = Image.new("RGB", (W, 2 * h + 60), (246, 248, 250)); y = 1
        a, P = view(cut_half(M.build(), y), -90, 8, w, h, (0, 0, 8.2), .041); d = ImageDraw.Draw(a); p = lambda x, z: P((x, y, z))
        for x in (-10, 10): arrow(d, [p(x, 10.3), p(x, 12.7)], RED, 15)
        arrow(d, [p(0, 4.6), p(0, 10.7)], BLUE, 15)
        for x in (-14.4, 14.4): arrow(d, [p(x, 5), p(x, 9.9)], RED, 6)
        for s in (-1, 1): arrow(d, [p(s * 27.5, 2.9), p(s * 20.2, 2.9), p(s * 20.2, 8.5), p(s * 16.6, 8.5), p(s * 16.6, 9.6)], AMB, 9)
        for x in (-8, -16, 8, 16): arrow(d, [p(x, -1.2), p(x, 3.7)], GRN, 9)
        b, e, q = section_new(860, zc=6.3, scale=.041)
        im = Image.new("RGB", (W, h + 860), (246, 248, 250)); im.paste(a, (0, 0)); im.paste(b, (0, h)); d = ImageDraw.Draw(im); d.line([(60, h), (W - 60, h)], fill=(190, 198, 206), width=3)
        for t, yy in (("A", 60), ("B", h + 60)): d.ellipse([40, yy - 34, 108, yy + 34], fill=INK); d.text((74, yy), t, font=font(40), fill=(255, 255, 255), anchor="mm")
        off = lambda f: (lambda x, z: (f(x, z)[0], f(x, z)[1] + h)); q = off(q)
        callout(d, 5, (75, 520), p(-16, 5)); callout(d, 8, (75, 640), p(-24, 1)); callout(d, 1, (75, 190), p(-19, 13)); callout(d, 5, (75, h + 560), q(-17, 4)); callout(d, 19, (75, h + 440), q(-17.3, 7.4)); callout(d, 1, (75, h + 180), q(-20, 12)); callout(d, 16, (75, h + 770), q(-16, .4))
        callout(d, 17, (1525, h + 90), q(17, 14.3)); callout(d, 15, (1525, h + 740), q(25, 1))
        note(d, W, h + 860); save(im, "imp-04-before-after.png")
