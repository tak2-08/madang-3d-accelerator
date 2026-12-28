"""30-second tour of the improved version, from the same geometry as its drawings (build_improved.py).

Everything about cameras, words and files comes from build_video.py. Concept only, NOT to scale.
Run:  python3 build_video_improved.py [--quick]     (needs the same as build_video.py)
Writes ../images/madang-improved-tour.mp4, .avif and .webp.
"""
import numpy as np
from PIL import Image, ImageDraw
import build_model as m, build_improved as n, build_video as v
RED, BLUE, AMB, GRN, W, H = v.RED, v.BLUE, v.AMB, v.GRN, v.W, v.H
NEW, OLD = n.build(), m.build()
Z = 5.9                                                          # height looked at when the stack is closed
# seconds, then turn, tilt, look-at height, mm per pixel, how far apart, not used, cooler corner cut, front half cut
v.KEYS = [(0, -72, 28, 6.5, .080, 0, 0, 0, 0), (3.2, -60, 28, 6.5, .080, 0, 0, 0, 0), (5.8, -52, 24, 16.5, .158, 1, 0, 1, 0), (11.6, -40, 24, 16.5, .158, 1, 0, 1, 0),
          (14, -58, 28, 6.5, .080, 0, 0, 0, 0), (14.8, -62, 28, 6.5, .080, 0, 0, 0, 0), (16.6, -90, 9, Z, .0465, 0, 0, 0, 1), (21.9, -90, 9, Z, .0465, 0, 0, 0, 1),
          (22, -90, 9, Z, .08, 0, 999, 0, 1), (27, -90, 9, Z, .08, 0, 999, 0, 1), (27.01, -62, 28, 6.5, .080, 0, 0, 0, 0), (30, -51, 28, 6.5, .080, 0, 0, 0, 0)]
v.EVEN = {(0, 3.2), (5.8, 11.6), (27.01, 30)}
CUTS = (21.95, 27.)
def state(t):
    if 21.9 < t < 27: return v.KEYS[8][1:]
    return old_state(t)
old_state, v.state = v.state, state
def parts(apart, _, corner, half):
    B = [(l, mat, (*a[:2], a[2] + n.LIFT[l] * .8 * apart), (*b[:2], b[2] + n.LIFT[l] * .8 * apart), k) for l, mat, a, b, k in NEW]
    if corner > .01: B = m.cut_quarter(B, 22 - 21.5 * corner, -22 + 23 * corner, keep=("frame", "hbm", "cols", "sram", "core", "low", "lowduct"))
    return m.cut_half(B, -28 + 29 * half) if half > .01 else B
v.parts = parts

# ---- the old and the new design side by side ----
HW, HH, SC, UP = W // 2, 400, .0905, 45                           # each half: width, height, mm per pixel, distance from the top
def half_view(B, z): return m.view(m.cut_half(B, 1), -90, 9, HW, HH, (0, 0, z), SC, v.SS, v.NL)
def half_camera(z, right):
    e = np.radians(9); return lambda p: (HW / 2 + p[0] / SC + (HW if right else 0), UP + 20 + HH / 2 - ((p[2] - z) * np.cos(e) + p[1] * np.sin(e)) / SC)
plain = v.picture
def picture(s):
    if s[5] != 999: return plain(s)
    im = Image.new("RGB", (W, H), (246, 248, 250))
    for i, (B, z) in enumerate(((OLD, 7.), (NEW, 6.))): im.paste(half_view(B, z)[0], (i * HW, UP + 20))
    return im
v.picture = picture

def flows(d, P, t, y, new, k, t0):
    f = lambda pts, c, w, at, grow=.7: v.flow(d, [P((x, y, z)) for x, z in pts], c, round(w * k), t, t0 + at, grow)
    for x in (-10, 10): f([(x, 10.2), (x, 12.6)], RED, 13, .1, .5)
    if new:
        f([(0, 8.6), (0, 11.8)], BLUE, 13, .4)
        for x in (-13.5, 0, 13.5): f([(x, 6.2), (x, 1.9)], BLUE, 13, .8)
    else:
        f([(0, 4.6), (0, 11.2)], BLUE, 13, .4)
        for x in (-14.4, 14.4): f([(x, 5), (x, 9.9)], RED, 6, .8)
def arrows(d, P, t):
    if 16.7 <= t <= 19.2: flows(d, P, t, 1, True, 1, 16.7)
    if 19.2 < t <= 21.9:
        for s in (-1, 1):
            v.flow(d, [P((s * x, 1, z)) for x, z in ((28.6, 2.95), (20.3, 2.95), (20.3, 8.6), (16.4, 8.6), (16.4, 10))], AMB, 9, t, 19.3)
            v.flow(d, [P((s * x, 1, z)) for x, z in ((18.2, 8.6), (14.4, 8.6), (14.4, 6.8))], AMB, 7, t, 20.1, .5)
            v.flow(d, [P((s * 8.6, 1, 7.2)), P((s * 8.6, 1, 10.2))], GRN, 9, t, 20.5, .5)
    if 21.95 <= t < 27:
        flows(d, half_camera(7., False), t, 1, False, .62, 22.3); flows(d, half_camera(6., True), t, 1, True, .62, 23.4)
        F = v.font; ink = m.INK
        d.line([(W / 2, 30), (W / 2, 575)], fill=(190, 198, 206), width=3)
        for x, a in ((W / 4, "Before: water on one side"), (3 * W / 4, "Improved: water on both sides")): d.text((x, 40), a, font=F(27), fill=ink, anchor="mm")
        for x, val, col, at in ((60, 19.5, (42, 120, 214), 22.6), (HW + 60, 36.0, (235, 104, 52), 23.7)):
            u = float(np.clip((t - at) / .9, 0, 1)); u = u * u * (3 - 2 * u)
            d.rounded_rectangle([x, 512, x + 520, 536], 5, fill=(222, 227, 232))
            if u > .02: d.rounded_rectangle([x, 512, x + 520 * val / 36 * u, 536], 5, fill=col)
            d.text((x, 492), "Memory speed", font=F(22), fill=ink, anchor="lm"); d.text((x + 520, 492), f"{val:.1f} TB/s", font=F(26), fill=ink, anchor="rm")
            d.text((x, 556), "Hottest memory: " + ("85°C, at its limit" if val < 30 else "66°C, at full speed"), font=F(22), fill=ink, anchor="lm")
v.arrows = arrows
v.TAGS_END = 11.9
v.TAGS = [(5.9, (-21, -21, 58.), "Water block with ducts"), (6.7, (-17.5, -17.5, 36.8), "8 compute cores"), (7.5, (-21.8, -21.8, 27.), "SRAM layer"),
          (8.3, (-17.5, -17.5, 16.3), "HBM, base die on top"), (9.1, (-18.6, -18.6, -6.3), "Lower water plate")]
v.SAY = [(0, 3.3, "MADANG, improved version: cooling from both sides"), (3.7, 8.1, "The ring, the empty centre and the SRAM layer stay"),
         (8.3, 11.8, "New: the memory is flipped, with a water plate under it"), (12.2, 15.6, "The parts close into one stack"),
         (16.5, 19.15, "Core heat leaves upward, memory heat leaves downward"), (19.25, 21.8, "Power from the sides, memory data straight up"),
         (22.1, 26.9, "Paper estimate, 40°C water at the chip"), (27.2, 30.1, "On paper, all nine memory stacks run at full HBM4E speed")]
words = v.compose
def compose(im, s, t):
    im = words(im, s, t); k = min(1, min(abs(t - c) for c in CUTS) / .25)      # short fade at the two cuts
    return im if k >= 1 else Image.blend(Image.new("RGB", im.size, (246, 248, 250)), im, k)
v.compose = compose

if __name__ == "__main__": v.make("madang-improved-tour")
