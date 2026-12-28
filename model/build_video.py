"""30-second tour of the structure, from the same geometry as the drawings (build_model.py).

Renders the pictures, then writes the English words on top. Concept only, NOT to scale.
Run:  python3 build_video.py            (needs numpy, numba, pillow, ffmpeg with libx264 and libsvtav1, takes about an hour)
      python3 build_video.py --quick    (small, 6 frames per second, for a look)
Writes ../images/madang-tour.mp4, the .avif that plays on the front page, and a .webp for browsers without AVIF.
"""
import os, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw
import build_model as m

QUICK = "--quick" in sys.argv
W, H, T = 1280, 720, 30.
FPS = 6 if QUICK else 24
SS, NL = (1, 4) if QUICK else (2, 4)
RED, BLUE, AMB, GRN = (206, 38, 30), (8, 60, 150), (190, 116, 0), (20, 120, 70)

# ---- camera and parts over time: seconds, then turn, tilt, look-at height, mm per pixel, how far apart, extra lift of the cooler, cooler corner cut, front half cut
KEYS = [(0, -72, 30, 5, .080, 0, 0, 0, 0), (3.5, -56, 30, 5, .080, 0, 0, 0, 0), (6.5, -50, 25, 22, .128, 1, 0, 1, 0), (11.5, -42, 25, 22, .128, 1, 0, 1, 0),
        (14, -50, 50, 1.5, .100, 0, 120, 1, 0), (17.5, -46, 50, 1.5, .100, 0, 120, 1, 0), (17.7, -46, 50, 1.5, .100, 0, 120, 0, 0), (20, -52, 30, 5, .080, 0, 0, 0, 0),
        (22, -90, 9, 5.8, .0455, 0, 0, 0, 1), (27.2, -90, 9, 5.8, .0455, 0, 0, 0, 1), (28.6, -58, 30, 5, .080, 0, 0, 0, 0), (30, -53, 30, 5, .080, 0, 0, 0, 0)]
EVEN = {(0, 3.5), (6.5, 11.5), (14, 17.5), (28.6, 30)}                                                 # steady turn, the rest eases in and out
def state(t):
    for a, b in zip(KEYS, KEYS[1:]):
        if t <= b[0]:
            u = (t - a[0]) / (b[0] - a[0]); u = u if (a[0], b[0]) in EVEN else u * u * (3 - 2 * u)
            return tuple(round(p + (q - p) * u, 4) for p, q in zip(a[1:], b[1:]))
    return KEYS[-1][1:]
BASE = m.build()
def parts(apart, lift, corner, half):
    B = []
    for l, mat, a, b, k in BASE:
        z = m.LIFT[l] * .8 * apart + (lift if l == "cooler" else 0); B.append((l, mat, (*a[:2], a[2] + z), (*b[:2], b[2] + z), k))
    if corner > .01: B = m.cut_quarter(B, 22 - 21.5 * corner, -22 + 23 * corner, keep=("base", "hbm", "power", "sram", "core"))
    if lift > 100: B = [q for q in B if q[0] != "cooler"]                                               # already out of the picture
    return m.cut_half(B, -27 + 28 * half) if half > .01 else B
def middle(s):                                                   # what the camera looks at; the opened stack stands a little to the right, beside its names
    a = np.radians(s[0]); return np.array([np.sin(a), -np.cos(a), 0]) * 17 * s[4] + (0, 0, s[2])
def camera(s):
    az, el, _, scale = s[:4]; a, e = np.radians(az), np.radians(el); c = middle(s)
    right = np.array([-np.sin(a), np.cos(a), 0]); fw = -np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)]); up = np.cross(right, fw)
    return lambda p: (W / 2 + (np.array(p, float) - c) @ right / scale, H / 2 - (np.array(p, float) - c) @ up / scale)

# ---- words ----
SAY = [   # from, to, words
    (0, 3.6, "MADANG: an AI chip with an empty centre"),
    (3.9, 11.4, "Four tiers, stacked"),
    (12.2, 14.6, "Eight cores in a ring. The centre stays open"),
    (14.7, 17.5, "SRAM carries data between cores, under the centre"),
    (17.8, 20.8, "One water-cooled block covers the top and fills the centre"),
    (21.8, 24.5, "Heat leaves through the top and the centre"),
    (24.6, 27.2, "Core power from the sides, memory power from below"),
    (27.6, 30.1, "Paper estimate: 19.5 TB/s with the memory held at 85°C, about 1 kW")]
TAGS_END = 11.7
NOTE = "Concept model, not to scale. No real chip exists"
TAGS = [   # appears at, point on the part, height of the words, words
    (6.6, (-21.5, -21.5, 49), "Water block"),
    (7.4, (-17.5, -17.5, 34.3), "8 compute cores"),
    (8.2, (-21.5, -21.5, 22.2), "SRAM layer"),
    (9.0, (-17.5, -17.5, 10), "9 HBM memory stacks")]
font = m.font
def picture(s): return m.view(parts(*s[4:]), s[0], s[1], W, H, middle(s), s[3], SS, NL)[0]                 # without words
def ramp(t, a, b, d=.35): return float(np.clip(min((t - a) / d, (b - t) / d), 0, 1))

def flow(d, pts, color, w, t, start, grow=.9):
    """an arrow that grows along its path, then carries light dots along it"""
    if t < start: return
    p = np.array(pts, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; at = lambda s: tuple(float(np.interp(s, L, p[:, k])) for k in (0, 1))
    s = L[-1] * min(1, (t - start) / grow)
    if s < 6: return
    m.arrow(d, [tuple(q) for q, l in zip(p, L) if l < s - 3] + [at(s)], color, w)
    if s >= L[-1]:
        for q in np.arange((t * 70) % 46, L[-1], 46): x, y = at(q); r = w * .28; d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255))
def arrows(d, P, t):
    if 14.7 <= t <= 17.5:
        z = 9.7; flow(d, [P((-12, 0, 11.3)), P((-5, 0, z)), P((5, 0, z)), P((10, 0, 11.3))], BLUE, 12, t, 14.9)
        flow(d, [P((0, 12, 11.3)), P((0, 5, z)), P((0, -5, z)), P((0, -10, 11.3))], BLUE, 12, t, 15.7)
    y = 1
    if 22 <= t <= 24.6:
        for x in (-10, 10): flow(d, [P((x, y, 10.3)), P((x, y, 12.9))], RED, 13, t, 22.1, .5)
        for x in (-14.4, 14.4): flow(d, [P((x, y, 5)), P((x, y, 9.9))], RED, 6, t, 22.5, .6)
        flow(d, [P((0, y, 4.6)), P((0, y, 11.4))], RED, 13, t, 22.9, .7)
        for s in (-1, 1): flow(d, [P((s * 9.4, y, 8.6)), P((s * 3.2, y, 8.6)), P((s * 3.2, y, 11.2))], RED, 7, t, 23.1, .7)
    if 24.6 < t <= 27.2:
        for s in (-1, 1): flow(d, [P((s * 27.4, y, 2.9)), P((s * 20.2, y, 2.9)), P((s * 20.2, y, 8.5)), P((s * 16.6, y, 8.5)), P((s * 16.6, y, 9.6))], AMB, 9, t, 24.7, .9)
        for x in (-7.6, -16, 7.6, 16): flow(d, [P((x, y, -1.3)), P((x, y, 3.9))], GRN, 9, t, 25.6, .5)
def compose(im, s, t):
    P = camera(s); im = im.convert("RGB"); arrows(ImageDraw.Draw(im), P, t); top = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(top)
    for t0, p, say in TAGS:
        a = ramp(t, t0, TAGS_END)
        if a > 0:
            x, y = P(p); f = font(28); tx = 40; A = int(255 * a); w = f.getlength(say)
            d.line([(tx + w + 14, y), (x, y)], fill=(*m.INK, A), width=4); d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(*m.INK, A)); d.text((tx, y), say, font=f, fill=(*m.INK, A), anchor="lm")
    for a, b, say in SAY:
        k = ramp(t, a - (1 if a == 0 else 0), b + (1 if b > T else 0))
        if k > 0:
            size = 34
            while font(size).getlength(say) > W - 110: size -= 1
            w = font(size).getlength(say) / 2 + 30; d.rounded_rectangle([W / 2 - w, 600, W / 2 + w, 666], 18, fill=(*m.INK, int(236 * k))); d.text((W / 2, 632), say, font=font(size), fill=(255, 255, 255, int(255 * k)), anchor="mm")
    d.text((W / 2, 694), NOTE, font=font(19), fill=(92, 102, 114, 255), anchor="mm")
    return Image.alpha_composite(im.convert("RGBA"), top).convert("RGB")

def make(title):
    keep = next((a.split("=")[1] for a in sys.argv if a.startswith("--frames=")), None); tmp = keep or tempfile.mkdtemp(); os.makedirs(tmp, exist_ok=True)
    N = int(T * FPS); seen = {}
    for i in range(N):                                           # pictures without words; a still camera needs only one
        s = state(i / FPS); path = os.path.join(tmp, f"{i:04d}.png")
        if s not in seen:
            seen[s] = path
            if not os.path.exists(path):
                im = picture(s); im.save(path + ".part", "PNG", compress_level=1); os.replace(path + ".part", path)
        if i % 24 == 0: print(f"frame {i} of {N}", flush=True)
    name = os.path.join(m.OUT, title); ff = ["ffmpeg", "-y", "-loglevel", "error"]
    out = subprocess.Popen(ff + ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20", "-preset", "slow",
                                 "-pix_fmt", "yuv420p", "-movflags", "+faststart", name + ".mp4",
                                 "-c:v", "libsvtav1", "-crf", "38", "-preset", "6", "-g", "120", "-pix_fmt", "yuv420p", "-loop", "0", name + ".avif"], stdin=subprocess.PIPE)
    for i in range(N): s = state(i / FPS); out.stdin.write(compose(Image.open(seen[s]), s, i / FPS).tobytes())
    out.stdin.close(); assert out.wait() == 0
    small = [compose(Image.open(seen[state(i / FPS)]), state(i / FPS), i / FPS).resize((800, 450), Image.LANCZOS) for i in range(0, N, max(1, FPS // 12))]
    small[0].save(name + ".webp", save_all=True, append_images=small[1:], duration=round(1000 * T / len(small)), loop=0, quality=60, method=4, kmin=17, kmax=18)   # a full picture every 18 keeps old edges from staying behind
    print({x: os.path.getsize(name + x) // 1024 for x in (".mp4", ".avif", ".webp")}, "KB")
    if not keep: shutil.rmtree(tmp)

if __name__ == "__main__": make("madang-tour")
