"""Sizes, cost and performance on paper, for the appendix of the long post.

None of this is a quote, a selling price or a measured result. Inputs marked [s] come from a public source
listed in the appendix, inputs marked [a] are our assumptions.
Run:  python3 product.py        (standard library only)
"""
import math

# ---- sizes (mm, mm2) ----
SHELF = 2.0                                 # SRAM tier past the HBM block on the two power sides: 0.5 gap + 1.2 column + 0.3 edge [a]
STACK = (39.5, 35 + 2 * SHELF)              # outline with that shelf; the HBM block alone is 39.5 x 35
CORE, LONG, TILE, HBM = 11 * 11., 32.8 * 11., STACK[0] * STACK[1] / 4, 12.8 * 11.   # HBM4-class footprint [s]
TILE_CACHE = 18 * 18.                       # part of a tile counted as cache, shelf left out
HEIGHT = 0.775 + 0.1 + 0.15 + 0.05 + 0.01   # HBM, SRAM, cores, two bond layers
AREA = dict(cores_8=8 * CORE, cores_2p2=2 * LONG + 2 * CORE, sram=4 * TILE, hbm=9 * HBM)

# ---- cost of one unit (USD) ----
def dies_per_wafer(a, scribe=0.1):
    a = (math.sqrt(a) + scribe) ** 2
    return math.pi * 150 ** 2 / a - math.pi * 300 / math.sqrt(2 * a)
def count_on_wafer(w, h, radius=147., scribe=0.1, steps=40):
    """whole w x h dies on a grid inside the usable radius (3 mm edge left out), best of many grid positions: a check on the formula"""
    w, h = w + scribe, h + scribe; best = 0
    for i in range(steps):
        for j in range(steps):
            n = 0
            for r in range(-int(radius / h) - 2, int(radius / h) + 2):
                y = max(abs((r + j / steps) * h), abs((r + 1 + j / steps) * h))
                if y < radius:
                    half = math.sqrt(radius ** 2 - y * y); n += math.floor(half / w - i / steps) - math.ceil(-half / w - i / steps)
            best = max(best, n)
    return best
def two_of_three(d0): return (y := math.exp(-d0 * LONG / 300)) ** 3 + 3 * y * y * (1 - y)      # long die with at least two good cores
def good_die(a, wafer, d0): return wafer / (dies_per_wafer(a) * math.exp(-d0 * a / 100))

CASES = {   #            N2 wafer [s], N5 wafer [s], defects/cm2, HBM $/GB [s], bonding+packaging, cooler, power parts+board+test, success per bond
    "low":    dict(n2=30e3, n5=16e3, d0=0.05, hbm=16.4, pack=1100, cool=150, test=480,  bond=0.995),
    "middle": dict(n2=33e3, n5=17.5e3, d0=0.10, hbm=40.0, pack=2000, cool=300, test=800,  bond=0.99),
    "high":   dict(n2=36e3, n5=19e3, d0=0.20, hbm=48.0, pack=4000, cool=600, test=1200, bond=0.98),
}
GB, TSV = 9 * 32, 1.2                       # nine 8-high 32 GB stacks [s]; 40 $/GB = the 5 $/Gb floor for HBM4E [s], 48 is ours [a]; +20 % for through-silicon vias [a]
def cost(c, two=False, tested_top=False, salvage=False):
    long_die = c["n2"] / (dies_per_wafer(LONG) * two_of_three(c["d0"])) if salvage else good_die(LONG, c["n2"], c["d0"])
    cores = 2 * long_die + 2 * good_die(CORE, c["n2"], c["d0"]) if two else 8 * good_die(CORE, c["n2"], c["d0"])
    sram = 4 * TSV * good_die(TILE, c["n5"], c["d0"]); hbm = GB * c["hbm"]; n = 4 if two else 8
    rest = c["pack"] + c["cool"] + c["test"]; parts = cores + sram + hbm + rest
    if tested_top:                          # cores bonded to the SRAM tier and tested before they meet the HBM
        total = ((cores + sram) / c["bond"] ** n + hbm + rest) / c["bond"] ** 13
    else: total = parts / c["bond"] ** (n + 13)
    return dict(cores=cores, sram=sram, hbm=hbm, pack=c["pack"], cool=c["cool"], test=c["test"], loss=total - parts, total=total)

# ---- performance ----
# name: memory GB, TB/s, dense FP8 PF, W, memory pJ/bit (ours: derived from makers' relative claims)
CHIPS = {                                   # B200: the 1,200 W version (the HGX B200 board lists 4.5 PF per GPU); Rubin: NVIDIA's per-GPU values
    "B200":   (192, 8.0, 5.0, 1200, 3.44),
    "Rubin":  (288, 22.0, 17.5, 2300, 2.46),
    "MI455X": (432, 23.3, 20.13, 2500, 2.46),
}
def rest_eff(k):                            # PF per W of everything except memory
    _, bw, pf, w, pj = CHIPS[k]; return pf / (w - bw * 8 * pj)
W_CORE, W_SRAM, W_CONV, W_IO = 480., 45., 58., 100.                     # last one: external links and margin [a], outside the stack, not in the heat model
W_STACK, BW_STACK = 35.4, 2.166             # cooling.py: HBM4E held at 85 C with 40 C water at the chip, converter loss right under the cores
eff = (rest_eff("Rubin") + rest_eff("MI455X")) / 2
rest = W_CORE + W_SRAM + W_CONV + W_IO
OURS = (GB, 9 * BW_STACK, eff * rest, rest + 9 * W_STACK, 2.05)
LOW = rest_eff("B200") * rest

# roofline: Llama 3.1 70B, 8-bit weights and 8-bit KV cache
PARAM = 70.6e9; KV = 2 * 80 * 8 * 128       # bytes per token: 2 x layers x KV heads x head size
CTX = 4096; EM, EC = 0.7, 0.5               # share of peak reached, memory and compute [a]
def step(bw, pf, batch):
    mem = (PARAM + batch * CTX * KV) / (bw * 1e12 * EM); comp = 2 * PARAM * batch / (pf * 1e15 * EC)
    return mem, comp, batch / max(mem, comp)
def prompt(pf): return pf * 1e15 * EC / (2 * PARAM)

if __name__ == "__main__":
    print({k: round(v) for k, v in AREA.items()}, f"stack {STACK[0]} x {STACK[1]} mm, {HEIGHT:.3f} mm tall")
    print(f"with a shelf on all four sides: SRAM tier {(39.5 + 2 * SHELF) * STACK[1]:.0f} mm2")
    print(f"dies per wafer: core {dies_per_wafer(CORE):.0f}, long {dies_per_wafer(LONG):.0f}, SRAM tile {dies_per_wafer(TILE):.0f}")
    for two in (False, True):
        for k, c in CASES.items(): print("2+2" if two else "8  ", k, {a: round(b) for a, b in cost(c, two).items()})
    for k, c in CASES.items():
        a = cost(c, True, salvage=True); print("2+2, long dies kept with 2 of 3 cores good,", k, {x: round(a[x]) for x in ("cores", "loss", "total")})
    print("counted on the wafer: " + ", ".join(f"{n} {count_on_wafer(w, h)}" for n, w, h in (("core", 11, 11), ("long", 32.8, 11), ("SRAM tile", STACK[0] / 2, STACK[1] / 2))))
    for two in (False, True): print("middle, top half tested first", "2+2" if two else "8", round(cost(CASES["middle"], two, True)["total"]))
    print(f"non-memory efficiency TF/W: " + ", ".join(f"{k} {rest_eff(k)*1e3:.1f}" for k in CHIPS) + f"; low case {LOW:.1f} PF")
    print(f"area ceiling at Rubin density (two full fields): {17.5 / (2 * 858) * 968:.1f} PF; SRAM {4*TILE_CACHE*1.78*.5/1024:.2f} GB")
    for k, (gb, bw, pf, w, _) in {"MADANG (paper estimate)": OURS, **CHIPS}.items():
        a, b = step(bw, pf, 1), step(bw, pf, 64)
        print(f"{k:24s} {gb} GB {bw:.1f} TB/s {pf:.1f} PF {w:.0f} W | bytes per 1000 ops {bw/pf:.2f} | per kW {bw/w*1e3:.1f} TB/s {pf/w*1e3:.1f} PF | "
              f"1 user {a[2]:.0f} tok/s | 64 users {b[2]:.0f} tok/s ({b[0]*1e3:.1f} ms memory, {b[1]*1e3:.1f} ms compute), per kW {b[2]/w*1e3:.0f} | prompt {prompt(pf):.0f} tok/s, per kW {prompt(pf)/w*1e3:.0f}")
