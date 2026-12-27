"""MADANG concept model: one geometry, every picture.

Builds the package out of boxes, exports STL files, and renders the assembled, cut-away, exploded
and cross-section views with a small ray caster (no GPU or display needed).
Concept only, NOT to scale: thicknesses are stretched so the layers can be seen.
Run:  python3 build_model.py      (needs numpy, numba, pillow; writes ../images/*.png and *.stl)
"""
import os, struct, sys
import numpy as np
from numba import njit, prange
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "images")
COL = dict(cooler=(0.60, 0.74, 0.86), core=(0.87, 0.42, 0.28), sram=(0.35, 0.66, 0.52), seat=(0.55, 0.88, 0.95),
           hbm=(0.44, 0.45, 0.72), hbm2=(0.56, 0.57, 0.82), column=(0.90, 0.62, 0.20), rail=(0.95, 0.72, 0.22), small=(0.95, 0.62, 0.42),
           water=(0.16, 0.47, 0.86), base=(0.36, 0.42, 0.46), interposer=(0.62, 0.65, 0.66))
DRAFT = "--draft" in sys.argv

def build(underside=False, ring=False):
    """list of (layer, material, lo, hi); x, y in mm, z stretched"""
    B = []
    def box(layer, mat, x0, x1, y0, y1, z0, z1): B.append((layer, mat, (x0, y0, z0), (x1, y1, z1), 0))
    cells = [(12 * i, 12 * j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    box("base", "base", -26, 26, -26, 26, 0, 2); box("base", "interposer", -23, 23, -23, 23, 2, 2.6)
    for s in (-1, 1):                                                        # power rails on all four sides
        a, b = sorted((s * 22.9, s * 25.2))
        box("base", "rail", a, b, -20, 20, 2, 3.6); box("base", "rail", -20, 20, a, b, 2, 3.6)
    for cx, cy in cells:                                                     # nine HBM stacks
        for k in range(8):
            z = 2.8 + k * 0.62
            box("hbm", "hbm" if k % 2 else "hbm2", cx - 5.5, cx + 5.5, cy - 5.5, cy + 5.5, z, z + 0.56)
    p0, p1 = (22.9, 24.1) if ring else (19.6, 20.8); led = 24.3 if ring else 21.5
    for s in (-1, 1):                                                        # high-voltage columns that carry the SRAM ledge
        a, b = sorted((s * p0, s * p1))
        for t in np.arange(-18, 18.1, 3):
            box("power", "column", a, b, t - .6, t + .6, 2.6, 7.9); box("power", "column", t - .6, t + .6, a, b, 2.6, 7.9)
    for sx in (-1, 1):                                                       # SRAM tier: four quadrants, each meets the post
        for sy in (-1, 1):
            f = lambda s, p, q: sorted((s * p, s * q))
            box("sram", "sram", *f(sx, .15, led), *f(sy, .15, led), 7.9, 9.3)
            box("sram", "seat", *f(sx, .15, 5.5), *f(sy, .15, 5.5), 9.3, 9.45)   # the cool seat
    for cx, cy in cells:                                                     # eight compute chiplets, no ninth
        if (cx, cy) != (0, 0): box("core", "core", cx - 5.5, cx + 5.5, cy - 5.5, cy + 5.5, 9.45, 11.2)
    # one-piece water-cooled block: plate + post. Channels run along y; over the post they dip down into it.
    c = lambda *p: box("cooler", "cooler", *p); w = lambda *p: box("cooler", "water", *p)
    c(-5.4, 5.4, -5.4, 5.4, 9.45, 9.95)                                      # post floor, sits on the cool seat
    for s in (-1, 1):
        a, b = sorted((s * 4.5, s * 5.4)); c(a, b, -5.4, 5.4, 9.95, 12.4); c(-4.5, 4.5, a, b, 9.95, 12.4)
        a, b = sorted((s * 5.4, s * 21.5)); c(a, b, -21.5, 21.5, 11.2, 12.4); c(-5.4, 5.4, a, b, 11.2, 12.4)
        a, b = sorted((s * 20.7, s * 21.5)); c(-21.5, 21.5, a, b, 12.4, 14.4); c(a, b, -20.7, 20.7, 12.4, 14.4)
    edges = np.linspace(-20.7, 20.7, 24)                                     # 23 slots: water, wall, water, ...
    for i in range(23):
        x0, x1 = edges[i], edges[i + 1]
        (w if i % 2 else c)(x0, x1, -18.5, 18.5, 12.4, 14.4)
        if 9 <= i <= 13: (w if i % 2 else c)(x0, x1, -4.5, 4.5, 9.95, 12.4)      # the wells in the post
    for s in (-1, 1): a, b = sorted((s * 18.5, s * 20.7)); w(-20.7, 20.7, a, b, 12.4, 14.4)   # headers
    c(-21.5, 21.5, -21.5, 21.5, 14.4, 15.2)
    for x, y in ((-13, -16.5), (13, 16.5)):                                  # inlet and outlet
        B.append(("cooler", "cooler", (x - 3, y - 3, 15.2), (x + 3, y + 3, 18.2), 1)); B.append(("cooler", "water", (x - 2.1, y - 2.1, 15.3), (x + 2.1, y + 2.1, 18.3), 1))
    if ring:                                                                 # variant: water ring around the HBM block
        for m, r0, r1, z0, z1 in (("cooler", 18, 22, 2.65, 3.4), ("cooler", 18, 22, 7.0, 7.75), ("cooler", 18, 18.7, 3.4, 7.0), ("cooler", 21.3, 22, 3.4, 7.0), ("water", 18.7, 21.3, 3.4, 7.0)):
            for s in (-1, 1):
                a, b = sorted((s * r0, s * r1)); box("ring", m, a, b, -r1, r1, z0, z1); box("ring", m, -r0, r0, a, b, z0, z1)
    if underside:                                                            # option: water plate in the middle, wiring on the rim
        B = [b for b in B if b[0] != "base" or b[1] == "rail"]
        B0 = B; r = 18.9
        for m, q, z0, z1 in (("base", 26, 0, 2), ("interposer", 23, 2, 2.6)):
            for x0, x1, y0, y1 in ((-q, -r, -q, q), (r, q, -q, q), (-r, r, -q, -r), (-r, r, r, q)): B0.append(("base", m, (x0, y0, z0), (x1, y1, z1), 0))
        e = np.linspace(-17.7, 17.7, 20); add = lambda m, *p: B0.append(("under", m, (p[0], p[2], p[4]), (p[1], p[3], p[5]), 0))
        for i in range(19): add("water" if i % 2 else "cooler", e[i], e[i + 1], -17.7, 17.7, -.2, 1.7)
        for s in (-1, 1):
            a, b = sorted((s * 17.7, s * 18.6)); add("cooler", a, b, -18.6, 18.6, -.2, 1.7); add("cooler", -17.7, 17.7, a, b, -.2, 1.7)
        add("cooler", -18.6, 18.6, -18.6, 18.6, 1.7, 2.65); add("cooler", -18.6, 18.6, -18.6, 18.6, -1, -.2)
    return B

def build22():
    """variant: two long dies + two small dies, HBM4-size stacks, cooler rim on the ledge of the x sides, core power on the y sides"""
    B = []
    def box(layer, mat, x0, x1, y0, y1, z0, z1): B.append((layer, mat, (x0, y0, z0), (x1, y1, z1), 0))
    box("base", "base", -26, 26, -26, 26, 0, 2); box("base", "interposer", -23, 23, -23, 23, 2, 2.6)
    for s in (-1, 1): a, b = sorted((s * 22.9, s * 25.2)); box("base", "rail", -20, 20, a, b, 2, 3.6)
    for cx in (-13.3, 0, 13.3):
        for cy in (-12, 0, 12):
            for k in range(8): z = 2.8 + k * .62; box("hbm", "hbm" if k % 2 else "hbm2", cx - 6.4, cx + 6.4, cy - 5.5, cy + 5.5, z, z + .56)
    for s in (-1, 1):
        a, b = sorted((s * 19.6, s * 20.8))
        for t in np.arange(-18, 18.1, 3): box("power", "column", t - .6, t + .6, a, b, 2.6, 7.9)
        for r in (-1, 1): f = lambda q, p, w: sorted((q * p, q * w)); box("sram", "sram", *f(s, .15, 20), *f(r, .15, 21.5), 7.9, 9.3)
        a, b = sorted((s * 17.8, s * 19.7)); box("sram", "seat", a, b, -17.4, 17.4, 9.3, 9.45); box("cooler", "cooler", a, b, -17.4, 17.4, 9.45, 11.2)
        a, b = sorted((s * 6.5, s * 17.5)); box("core", "core", a, b, -16.4, 16.4, 9.45, 11.2)
        a, b = sorted((s * 5.4, s * 16.4)); box("core", "small", -5.5, 5.5, a, b, 9.45, 11.2)
    box("sram", "seat", -5.3, 5.3, -4.9, 4.9, 9.3, 9.45)
    c = lambda *p: box("cooler", "cooler", *p); w = lambda *p: box("cooler", "water", *p)
    c(-5.3, 5.3, -4.9, 4.9, 9.45, 9.95)
    for s in (-1, 1):
        a, b = sorted((s * 4.5, s * 5.3)); c(a, b, -4.9, 4.9, 9.95, 12.4); a, b = sorted((s * 4., s * 4.9)); c(-4.5, 4.5, a, b, 9.95, 12.4)
        a, b = sorted((s * 5.3, s * 21.5)); c(a, b, -21.5, 21.5, 11.2, 12.4); a, b = sorted((s * 4.9, s * 21.5)); c(-5.3, 5.3, a, b, 11.2, 12.4)
        a, b = sorted((s * 20.7, s * 21.5)); c(-21.5, 21.5, a, b, 12.4, 14.4); c(a, b, -20.7, 20.7, 12.4, 14.4)
        a, b = sorted((s * 18.5, s * 20.7)); w(-20.7, 20.7, a, b, 12.4, 14.4)
    e = np.linspace(-20.7, 20.7, 24)
    for i in range(23):
        (w if i % 2 else c)(e[i], e[i + 1], -18.5, 18.5, 12.4, 14.4)
        if 9 <= i <= 13: (w if i % 2 else c)(e[i], e[i + 1], -4., 4., 9.95, 12.4)
    c(-21.5, 21.5, -21.5, 21.5, 14.4, 15.2)
    return B

LIFT = dict(base=0, hbm=6, power=6, sram=17, core=30, cooler=44)
def explode(B): return [(l, m, (*a[:2], a[2] + LIFT[l]), (*b[:2], b[2] + LIFT[l]), k) for l, m, a, b, k in B]
def cut_half(B, y): return [(l, m, (a[0], max(a[1], y), a[2]), b, k) for l, m, a, b, k in B if (a[1] if k else b[1]) > y]
def cut_quarter(B, x, y, keep=("base",)):
    """remove the corner x > x0, y < y0"""
    R = []
    for l, m, a, b, k in B:
        if l in keep: R.append((l, m, a, b, k)); continue
        if k:
            if a[0] < x or b[1] > y: R.append((l, m, a, b, k))
            continue
        if a[0] < x: R.append((l, m, a, (min(b[0], x), b[1], b[2]), 0))
        if b[0] > x and b[1] > y: R.append((l, m, (max(a[0], x), max(a[1], y), a[2]), b, 0))
    return R

SEG = 48
def stl(B, path):
    f = [(0,2,3),(0,3,1),(4,5,7),(4,7,6),(0,1,5),(0,5,4),(2,6,7),(2,7,3),(0,4,6),(0,6,2),(1,3,7),(1,7,5)]
    with open(path, "wb") as o:
        n = sum(4 * SEG if k else 12 for *_, k in B)
        o.write(b"MADANG concept model, not to scale".ljust(80)); o.write(struct.pack("<I", n))
        def tri(*p):
            n = np.cross(p[1] - p[0], p[2] - p[0]); n = n / np.linalg.norm(n)
            o.write(struct.pack("<12fH", *n, *p[0], *p[1], *p[2], 0))
        for _, _, a, b, k in B:
            if k:
                cx, cy, r = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (b[0] - a[0]) / 2
                P = lambda i, z: np.array([cx + r * np.cos(2 * np.pi * i / SEG), cy + r * np.sin(2 * np.pi * i / SEG), z])
                lo, hi = np.array([cx, cy, a[2]]), np.array([cx, cy, b[2]])
                for i in range(SEG):
                    tri(P(i, a[2]), P(i + 1, a[2]), P(i + 1, b[2])); tri(P(i, a[2]), P(i + 1, b[2]), P(i, b[2]))
                    tri(hi, P(i, b[2]), P(i + 1, b[2])); tri(lo, P(i + 1, a[2]), P(i, a[2]))
                continue
            v = [np.array([(a, b)[i & 1][0], (a, b)[i >> 1 & 1][1], (a, b)[i >> 2][2]]) for i in range(8)]
            for t in f: tri(*[v[i] for i in t])

@njit(fastmath=True)
def slab(o, d, lo, hi):
    t0 = -1e9; t1 = 1e9; a0 = 0
    for k in range(3):
        dk = d[k] if abs(d[k]) > 1e-9 else 1e-9
        a = (lo[k] - o[k]) / dk; b = (hi[k] - o[k]) / dk
        if a > b: a, b = b, a
        if a > t0: t0 = a; a0 = k
        if b < t1: t1 = b
    return t0, t1, a0

@njit(fastmath=True)
def hit(o, d, G, lo, hi, kind, tmax, anyhit):
    """nearest hit: (box index, distance, face axis); axis 3 = side of a vertical cylinder. G = layer bounds"""
    best = tmax; bi = -1; ax = 0
    for g in range(G.shape[0]):
        t0, t1, _ = slab(o, d, G[g, :3], G[g, 3:6])
        if t0 >= t1 or t1 < 0 or t0 > best: continue
        for i in range(int(G[g, 6]), int(G[g, 7])):
            t0, t1, a0 = slab(o, d, lo[i], hi[i])
            if t0 >= t1 or t1 < 0: continue
            if kind[i] == 1:
                r = (hi[i, 0] - lo[i, 0]) / 2; x = o[0] - lo[i, 0] - r; y = o[1] - lo[i, 1] - r
                A = d[0] ** 2 + d[1] ** 2 + 1e-12; b = x * d[0] + y * d[1]; q = b * b - A * (x * x + y * y - r * r)
                if q <= 0: continue
                q = np.sqrt(q); c0 = (-b - q) / A; c1 = (-b + q) / A; dz = d[2] if abs(d[2]) > 1e-9 else 1e-9
                z0 = (lo[i, 2] - o[2]) / dz; z1 = (hi[i, 2] - o[2]) / dz
                if z0 > z1: z0, z1 = z1, z0
                t0 = max(c0, z0); a0 = 3 if c0 > z0 else 2
                if t0 >= min(c1, z1): continue
            if t0 > 1e-4 and t0 < best:
                best = t0; bi = i; ax = a0
                if anyhit: return bi, best, ax
    return bi, best, ax

@njit(parallel=True, fastmath=True)
def render(W, HH, org, ex, ey, fw, G, lo, hi, kind, col, sun, zfloor, nl):
    img = np.empty((HH, W, 3)); bg = np.array((0.965, 0.972, 0.98))
    for j in prange(HH):
        for i in range(W):
            o = org + ex * i + ey * j
            b, t, ax = hit(o, fw, G, lo, hi, kind, 1e9, False)
            tf = (zfloor - o[2]) / fw[2]
            if b < 0:
                p = o + fw * tf; n = np.array((0., 0., 1.)); c = bg.copy(); floor = True
            else:
                p = o + fw * t; n = np.zeros(3); c = col[b].copy()
                if ax == 3: n[0] = p[0] - (lo[b, 0] + hi[b, 0]) / 2; n[1] = p[1] - (lo[b, 1] + hi[b, 1]) / 2; n /= np.sqrt((n * n).sum())
                else: n[ax] = -np.sign(fw[ax])
                floor = False
            p = p + n * 2e-3; sh = 0.; ao = 0.
            for s in range(nl):                                   # soft sun + sky, golden-angle samples
                r = np.sqrt((s + .5) / nl); th = 2.39996 * s + (i * 12.9898 + j * 78.233) % 6.2832
                u, v = r * np.cos(th), r * np.sin(th)
                d = np.array((sun[0] + .10 * u, sun[1] + .10 * v, sun[2])); d /= np.sqrt((d * d).sum())
                k = 0.
                for q in range(3): k += d[q] * n[q]
                if k > 0 and hit(p, d, G, lo, hi, kind, 11., True)[0] < 0: sh += k
                w = np.sqrt(max(0., 1 - u * u - v * v))
                if ax == 2 or floor: d2 = np.array((u, v, w * n[2]))
                elif ax == 3:
                    d2 = np.array((u + n[0] * w, v + n[1] * w, w * .5)); d2 /= np.sqrt((d2 * d2).sum())
                elif ax == 1: d2 = np.array((u, w * n[1], v))
                else: d2 = np.array((w * n[0], u, v))
                if hit(p, d2, G, lo, hi, kind, 7., True)[0] < 0: ao += .75 + .25 * d2[2]
            sh /= nl; ao /= nl
            if floor: img[j, i] = c * (0.80 + 0.13 * min(1., ao) + 0.09 * sh)
            else: img[j, i] = c * (0.60 * ao + 0.62 * sh + .06)
    return img

def view(B, az, el, W, HH, centre, scale, ss=None, nl=None):
    ss = ss or (1 if DRAFT else 2); nl = nl or (6 if DRAFT else 20); B = sorted(B, key=lambda b: b[0])
    a, e = np.radians(az), np.radians(el)
    fw = -np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    right = np.array([-np.sin(a), np.cos(a), 0]); up = np.cross(right, fw)
    px = scale / ss; w, h = W * ss, HH * ss
    org = np.array(centre, float) - fw * 300 - right * px * w / 2 + up * px * h / 2
    lo = np.array([b[2] for b in B], float); hi = np.array([b[3] for b in B], float); col = np.array([COL[b[1]] for b in B])
    kind = np.array([b[4] for b in B]); names = [b[0] for b in B]; G = []
    for l in sorted(set(names)):
        i0 = names.index(l); i1 = i0 + names.count(l); G.append([*lo[i0:i1].min(0), *hi[i0:i1].max(0), i0, i1])
    sun = -0.55 * right * 1.0 - fw * 0.35; sun = np.array([sun[0], sun[1], 1.0]); sun /= np.linalg.norm(sun)
    im = render(w, h, org, right * px, -up * px, fw, np.array(G, float), lo, hi, kind, col, sun, lo[:, 2].min(), nl)
    im = (np.clip(im, 0, 1) ** (1 / 1.12) * 255).astype(np.uint8)
    img = Image.fromarray(im).resize((W, HH), Image.LANCZOS)
    def proj(p):
        d = np.array(p, float) - np.array(centre, float)
        return (W / 2 + d @ right / scale, HH / 2 - d @ up / scale)
    return img, proj

INK = (28, 36, 46)
def font(s): return ImageFont.truetype("DejaVuSans-Bold.ttf", s)
def callout(d, n, at, to, r=30):
    """numbered disc at `at`, leader to `to`; numbers mean the same in all four languages"""
    d.line([at, to], fill=INK, width=4); d.ellipse([to[0] - 7, to[1] - 7, to[0] + 7, to[1] + 7], fill=INK)
    d.ellipse([at[0] - r, at[1] - r, at[0] + r, at[1] + r], fill=(255, 255, 255), outline=INK, width=4)
    d.text(at, str(n), font=font(34), fill=INK, anchor="mm")
def arrow(d, pts, color, w=12):
    d.line(pts, fill=(255, 255, 255), width=w + 8, joint="curve"); (x0, y0), (x1, y1) = pts[-2:]
    v = np.array([x1 - x0, y1 - y0], float); v /= np.linalg.norm(v); n = np.array([-v[1], v[0]]); tip = np.array([x1, y1]) + v * w * 1.6
    g = lambda k: [tuple(tip + v * (k - 4)), tuple(np.array([x1, y1]) - v * k + n * (w * 1.25 + k)), tuple(np.array([x1, y1]) - v * k - n * (w * 1.25 + k))]
    d.polygon(g(4), fill=(255, 255, 255)); d.line(pts, fill=color, width=w, joint="curve"); d.polygon(g(0), fill=color)
def note(d, W, H): d.text((W - 24, H - 20), "CONCEPT MODEL  |  NOT TO SCALE", font=font(22), fill=(110, 120, 132), anchor="rs")
def save(im, name):
    im.convert("P", palette=Image.ADAPTIVE, colors=256).save(os.path.join(OUT, name), optimize=True); print(name, im.size)

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); B = build(); E = explode(B); W = 1600
    stl(B, os.path.join(OUT, "madang_assembled.stl")); stl(E, os.path.join(OUT, "madang_exploded.stl"))
    only = [a for a in sys.argv[1:] if a.isdigit()]; want = lambda n: not only or str(n) in only
    if want(1):   # assembled
        H = 1050; im, P = view(B, -58, 30, W, H, (0, 0, 8.5), 0.050); d = ImageDraw.Draw(im)
        callout(d, 1, (110, 300), P((-19, -8, 15.2))); callout(d, 9, (330, 90), P((-14.5, -17, 18.2))); callout(d, 9, (1300, 110), P((14, 17, 18.2)))
        callout(d, 3, (90, 560), P((-20, -21.5, 8.6))); callout(d, 6, (250, 960), P((-9, -20.8, 5)))
        callout(d, 7, (700, 990), P((6, -25.2, 2.8))); callout(d, 8, (1500, 830), P((26, -8, 1))); note(d, W, H); save(im, "01-assembled.png")
    if want(2):   # cut-away
        C = cut_quarter(B, .5, 1); H = 1130; im, P = view(C, -45, 33, W, H, (0, 0, 8), 0.0485); d = ImageDraw.Draw(im)
        callout(d, 1, (120, 330), P((-20, 0, 15.2))); callout(d, 9, (250, 170), P((-13.5, -17.5, 18.2))); callout(d, 9, (1360, 190), P((14, 17, 18.2)))
        callout(d, 2, (1530, 400), P((14, 1, 10.3))); callout(d, 3, (1540, 520), P((20.6, 1, 8.6)))
        callout(d, 4, (800, 940), P((2, 1, 9.4))); callout(d, 5, (980, 900), P((11, 1, 5))); callout(d, 6, (1530, 660), P((20.8, 9, 5.5)))
        callout(d, 7, (1400, 880), P((25.2, -5, 2.8))); callout(d, 8, (300, 990), P((-6, -26, 1))); note(d, W, H); save(im, "02-cutaway.png")
    if want(3):   # exploded; the cooler alone is cut open so the post shows
        E2 = cut_quarter(E, .5, 1, keep=("base", "hbm", "power", "sram", "core")); H = 1990
        im, P = view(E2, -48, 27, W, H, (0, 0, 32.2), 0.0475); d = ImageDraw.Draw(im); L = LIFT
        for n, at, p in ((9, (180, 130), (-13.5, -17.5, 62.2)), (1, (90, 560), (-19, -21.5, 57.3)), (1, (1500, 640), (4, 1, 53.9)), (2, (1530, 870), (17.5, -8, 40.3)),
                         (4, (90, 1130), (-3.5, -4.5, 26.45)), (3, (1530, 1130), (21.5, -8, 25.6)), (6, (1530, 1400), (20.8, -3, 11.5)), (5, (90, 1420), (-8, -17.5, 13.2)),
                         (7, (1500, 1680), (25.2, -5, 2.8)), (8, (1500, 1840), (26, -14, 1))): callout(d, n, at, P(p))
        note(d, W, H); save(im, "03-exploded.png")
    RED, BLUE, AMB, GRN = (206, 38, 30), (8, 60, 150), (190, 116, 0), (20, 120, 70); y = 1
    def section(kind, name, H, zc):
        U, R = kind == "under", kind == "ring"; S = cut_half(build(U, R), y); im, P = view(S, -90, 9, W, H, (0, 0, zc), 0.0362); d = ImageDraw.Draw(im)
        for x in (-10, 10): arrow(d, [P((x, y, 10.3)), P((x, y, 12.7))], RED, 16)
        for x in (-14.4, 14.4): arrow(d, [P((x, y, 5)), P((x, y, 9.9))], RED, 6)
        for s in (-1, 1): arrow(d, [P((s * 9.4, y, 8.6)), P((s * 3.4, y, 8.6)), P((s * 3.4, y, 10.7))], BLUE, 8)
        arrow(d, [P((0, y, 4.6)), P((0, y, 10.7))], BLUE, 16)
        px = 23.5 if R else 20.2                                          # core power: side rail, column, ledge, core
        for s in (-1, 1): arrow(d, [P((s * 27.5, y, 2.9)), P((s * px, y, 2.9)), P((s * px, y, 8.5)), P((s * 16.6, y, 8.5)), P((s * 16.6, y, 9.6))], AMB, 9)
        if U:
            for s in (-1, 1): arrow(d, [P((s * 17.4, y, 8.3)), P((s * 17.4, y, 6.6))], GRN, 7)      # HBM fed from above
            for x in (-9.2, -2.4, 2.4, 9.2): arrow(d, [P((x, y, 4.2)), P((x, y, 1.2))], BLUE, 14)
        else:
            for x in (-7.6, -16, 7.6, 16): arrow(d, [P((x, y, -1.6)), P((x, y, 3.7))], GRN, 9)      # HBM power and signals from below
        if R:
            for s in (-1, 1): arrow(d, [P((s * 15.6, y, 5.6)), P((s * 19.1, y, 5.6))], BLUE, 7)
        low = P((0, y, -4.6 if U else -4.2))[1]
        callout(d, 1, (330, 70), P((-16, y, 14.9))); callout(d, 9, (1420, 90), P((13, 14.5, 16.8))); callout(d, 2, (80, P((0, y, 12.2))[1]), P((-12.6, y, 10.6))); callout(d, 3, (80, P((0, y, 9.1))[1]), P((-21, y, 8.5)))
        callout(d, 4, (690, low), P((-2.2, y, 9.4))); callout(d, 5, (1130, low), P((12, y, 4))); callout(d, 6, (1530, P((0, y, 7.5))[1]), P((px + .2, y, 6)))
        callout(d, 7, (1440, low), P((24.6, y, 2.3))); callout(d, 8, (250, low), P((-21, y, 1)))
        if U: callout(d, 10, (470, low), P((-11, y, -.6)))
        if R: callout(d, 11, (470, low), P((-18.4, y, 4.6)))
        note(d, W, H); save(im, name)
    if want(4): section("main", "04-section.png", 960, 8.4)
    if want(5): section("under", "05-option-underside.png", 960, 8.2)
    if want(6): section("ring", "06-option-ring.png", 960, 8.4)
    def flat(name, H=880):   # plan view of the SRAM tier: the same trip round the ring and under the post
        im = Image.new("RGB", (W, H), (246, 248, 250)); d = ImageDraw.Draw(im); k = 15.6; c8 = lambda n, m=1: tuple(int(255 * min(1, v * m + (1 - m))) for v in COL[n])
        for ox, under in ((410, False), (1190, True)):
            Q = lambda x, y: (ox + x * k, 420 - y * k); R = lambda x, y, a, b, **q: d.rounded_rectangle([*Q(x - a, y + b), *Q(x + a, y - b)], 8, **q)
            for sx in (-1, 1):
                for sy in (-1, 1): R(sx * 10.825, sy * 10.825, 10.675, 10.675, fill=c8("sram", .45))
            for x in (-12, 0, 12):
                for y in (-12, 0, 12):
                    if x or y: R(x, y, 5.5, 5.5, fill=c8("core", .85))
            R(0, 0, 5.5, 5.5, fill=c8("cooler", .8), outline=(41, 120, 219), width=5)
            if under: arrow(d, [Q(-12, 0), Q(9.6, 0)], (8, 60, 150), 14); d.ellipse([Q(0, 0)[0] - 13, Q(0, 0)[1] - 13, Q(0, 0)[0] + 13, Q(0, 0)[1] + 13], fill=(255, 255, 255), outline=(8, 60, 150), width=5)
            else: arrow(d, [Q(-12, 0), Q(-12, 12), Q(12, 12), Q(12, 2.4)], RED, 14)
            for x in (-12, 12): d.ellipse([Q(x, 0)[0] - 17, Q(x, 0)[1] - 17, Q(x, 0)[0] + 17, Q(x, 0)[1] + 17], fill=INK if x < 0 else None, outline=INK, width=5)
            callout(d, "B" if under else "A", (ox, 60), Q(0, 21.6)); 
        callout(d, 2, (800, 130), (410 + 16 * k, 420 - 12 * k)); callout(d, 3, (800, 300), (410 + 20.8 * k, 420 - 6.4 * k)); callout(d, 4, (800, 600), (1190 - 3.4 * k, 420 + 3 * k))
        note(d, W, H); save(im, name)
    if want(7): flat("07-core-routes.png")
    if want(8):   # 2+2 variant, cooler off
        V = [q for q in build22() if q[0] != "cooler"]; H = 1050; im, P = view(V, -58, 38, W, H, (0, 0, 5), 0.0455); d = ImageDraw.Draw(im)
        callout(d, 12, (1500, 420), P((14, 5, 11.2))); callout(d, 12, (100, 330), P((-15, -3, 11.2))); callout(d, 13, (820, 80), P((0, 13, 11.2))); callout(d, 13, (330, 960), P((-1, -13, 11.2)))
        callout(d, 4, (1130, 90), P((1, 1, 9.45))); callout(d, 14, (1520, 600), P((18.8, 4, 9.45))); callout(d, 3, (100, 560), P((-19, -20.5, 9.3))); callout(d, 6, (620, 990), P((3, -20.8, 5.5))); callout(d, 5, (1500, 780), P((19.7, -6, 5)))
        note(d, W, H); save(im, "08-variant-2plus2.png")
    if want(9):   # section through the rim
        H = 960; im, P = view(cut_half(build22(), y), -90, 9, W, H, (0, 0, 8.4), 0.0362); d = ImageDraw.Draw(im)
        for x in (-10, 10): arrow(d, [P((x, y, 10.3)), P((x, y, 12.7))], RED, 16)
        for s in (-1, 1):
            arrow(d, [P((s * 18.75, y, 4.6)), P((s * 18.75, y, 11.4))], BLUE, 11); arrow(d, [P((s * 14, y, 5)), P((s * 14, y, 9.9))], RED, 6)
        arrow(d, [P((0, y, 4.6)), P((0, y, 10.7))], BLUE, 16)
        for x in (-10, 10): arrow(d, [P((x, y, -1.6)), P((x, y, 3.7))], GRN, 9)
        low = P((0, y, -4.2))[1]
        callout(d, 1, (330, 70), P((-16, y, 14.9))); callout(d, 12, (80, P((0, y, 12.2))[1]), P((-15.6, y, 10.6))); callout(d, 3, (80, P((0, y, 8.6))[1]), P((-19.6, y, 8.5))); callout(d, 14, (1520, P((0, y, 11.4))[1]), P((19.4, y, 10.2)))
        callout(d, 4, (690, low), P((-2.2, y, 9.4))); callout(d, 5, (1130, low), P((12, y, 4))); callout(d, 8, (250, low), P((-21, y, 1))); note(d, W, H); save(im, "09-ledge-rim.png")
