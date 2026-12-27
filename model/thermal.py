"""Toy steady-state conduction model of the MADANG stack (finite volume, one quarter by symmetry).

This is an order-of-magnitude check of heat PATHS, not a design simulation.
No fluid flow, uniform power per die except in the named hot-spot cases, no temperature-dependent properties.
Every input below is either cited in the long post or a stated assumption.
Run:  python3 thermal.py        (needs numpy, scipy; a few seconds)
"""
import json, sys
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sla

# geometry [m]: 3x3 cells, 12 mm pitch, 11 mm dies. Quarter domain = 18 x 18 mm, origin at the package centre.
H = 0.5e-3; N = 36
C = (np.arange(N) + .5) * H
X, Y = np.meshgrid(C, C, indexing="ij")
cell = lambda a: (a >= 6e-3).astype(int)              # 0 = centre column, 1 = outer column
CX, CY = cell(X), cell(Y)
inside = lambda a: np.where(a < 6e-3, a < 5.5e-3, (a > 6.5e-3) & (a < 17.5e-3))
DIE = inside(X) & inside(Y)                           # on a die (not in a gap)
CEN = (CX + CY) == 0; EDGE = (CX + CY) == 1; CORN = (CX + CY) == 2
AREA_DIE = 121e-6

T_COOL = 40.0      # coolant [C], assumption
H_TOP = 5e4        # conventional water cold plate, effective, per base area [W/m2K], assumption
H_MICRO = 2e5      # microchannel water cooler, per base area [W/m2K]; about the value estimated for a
                   # silicon microchannel cooler at 1.25 l/min over 3.5 cm2 (Electronics Cooling, Nov 2007)
H_WEAK = 100.0     # uncooled package underside [W/m2K], assumption
SI, CU, MOLD, TIM = 120., 390., 0.8, 5.
HBM_H = 0.72e-3    # HBM stack height; the HBM4 package limit is 0.775 mm
P_CORE, P_SRAM, P_HBM = 60., 5., 20.   # W per core chiplet / per cell of SRAM / per HBM stack

P_PHY = 10.                            # W of memory-link / controller / regulator heat per outer cell, for the "cool seat" test

SPOT = 0.                              # share of each core's power squeezed into a 3 x 3 mm hot spot (0 = uniform)
T_SRAM = 0.1e-3                        # SRAM tier thickness; 1 um stands for "no SRAM tier, cores straight on the HBM"

def layers(mode, barrier, solid, phy=None):
    """list of (thickness, kxy map, kz map, power-density map, tag), bottom -> top"""
    f = lambda die, gap, m=DIE: np.where(m, float(die), float(gap))
    deep = mode == "deep"
    L = []
    q = np.where(DIE, P_HBM / AREA_DIE / HBM_H, 0.)
    kxy, kz = f(100, MOLD), f(7, MOLD)                 # HBM: measured effective values (Chalise & Cahill)
    if deep:
        q = np.where(CEN, 0., q); kxy = np.where(CEN & DIE, CU, kxy); kz = np.where(CEN & DIE, CU, kz)
    for _ in range(6): L.append((HBM_H / 6, kxy, kz, q, "hbm"))
    kb, tb = (0.3, 0.1e-3) if barrier else (2.0, 0.05e-3)
    k = np.full_like(X, kb)
    if deep: k = np.where(CEN & DIE, CU, k)
    for _ in range(2): L.append((tb / 2, k, k, 0 * X, "bond"))
    k = np.full_like(X, SI)
    if deep: k = np.where(CEN & DIE, CU, k)
    qs = np.full_like(X, 9 * P_SRAM / (36e-3) ** 2 / T_SRAM)      # one continuous tier: its heat is spread evenly, as in variants.py
    near = lambda a: (np.where(a < 6e-3, a, abs(a - 12e-3)) < 1.5e-3)   # a 3 x 3 mm block in the middle of a cell
    if phy == "under cores":
        qs = qs + np.where(near(X) & near(Y) & ~CEN, P_PHY / 9e-6 / T_SRAM, 0.)
    if phy == "under post":                            # the same total heat spread over the centre cell
        qs = qs + np.where(CEN & DIE, 8 * P_PHY / AREA_DIE / T_SRAM, 0.)
    L.append((T_SRAM, k, k, qs, "sram"))
    core = DIE if solid else (DIE & ~CEN)
    ncore = 9 if solid else 8
    pc = 8 * P_CORE / ncore
    post = np.zeros_like(DIE) if solid else (DIE & CEN)
    has_post = mode in ("post", "deep")
    def put(core_k, post_k):
        k = np.where(core, core_k, MOLD)
        return np.where(post, post_k if has_post else MOLD, k)
    k = put(2., CU if deep else TIM); L.append((0.01e-3, k, k, 0 * X, "hb"))
    qc = np.where(core, pc / AREA_DIE * (1 - SPOT), 0.) + np.where(core & near(X) & near(Y), pc * SPOT / 9e-6, 0.)
    for i in range(3):
        k = put(SI, CU if (deep or i) else TIM)
        L.append((0.05e-3, k, k, qc / 0.05e-3 * (i == 0), "core"))
    k = put(TIM, CU); k = np.where(~DIE, MOLD, k)
    L.append((0.05e-3, k, k, 0 * X, "tim"))
    k = np.full_like(X, CU)
    for _ in range(4): L.append((0.5e-3, k, k, 0 * X, "plate"))
    return L

def solve(mode="post", barrier=False, solid=False, h_bot=None, phy=None, h_top=None, wet_post=False, t_cool=None, p_core=None, ring=0., p_hbm=None, spot=None, t_sram=None):
    """h_top / t_cool / p_core override the defaults; wet_post adds water channels right behind the post foot;
    ring = side coefficient of a water ring touching the outer side faces of the HBM block"""
    for name, val in (("P_CORE", p_core), ("P_HBM", p_hbm), ("SPOT", spot), ("T_SRAM", t_sram)):   # run once with a changed input
        if val is not None:
            keep = globals()[name]; globals()[name] = val
            kw = dict(p_core=p_core, p_hbm=p_hbm, spot=spot, t_sram=t_sram); kw[name.lower()] = None
            try: return solve(mode, barrier, solid, h_bot, phy, h_top, wet_post, t_cool, ring=ring, **kw)
            finally: globals()[name] = keep
    h_top = H_TOP if h_top is None else h_top; t0 = T_COOL if t_cool is None else t_cool
    h_bot = H_WEAK if h_bot is None else h_bot
    L = layers(mode, barrier, solid, phy); nz = len(L); n = N * N * nz
    idx = np.arange(n).reshape(nz, N, N)
    dz = np.array([l[0] for l in L]); kx = np.stack([l[1] for l in L]); kz = np.stack([l[2] for l in L])
    q = np.stack([l[3] for l in L]) * dz[:, None, None] * H * H
    d = np.zeros(n); r, c, v = [], [], []
    def link(a, b, g):
        a, b, g = a.ravel(), b.ravel(), g.ravel()
        r.extend([a, b]); c.extend([b, a]); v.extend([-g, -g]); np.add.at(d, a, g); np.add.at(d, b, g)
    hm = lambda a, b: 2 * a * b / (a + b)
    t = dz[:, None, None]
    link(idx[:, 1:], idx[:, :-1], hm(kx[:, 1:], kx[:, :-1]) * t)
    link(idx[:, :, 1:], idx[:, :, :-1], hm(kx[:, :, 1:], kx[:, :, :-1]) * t)
    gz = H * H / (t[1:] / 2 / kz[1:] + t[:-1] / 2 / kz[:-1])
    link(idx[1:], idx[:-1], gz)
    gt = H * H / (1 / h_top + dz[-1] / 2 / kz[-1]); gb = H * H / (1 / h_bot + dz[0] / 2 / kz[0])
    d[idx[-1].ravel()] += gt.ravel(); d[idx[0].ravel()] += gb.ravel()
    tag = [l[4] for l in L]; wet = np.zeros((N, N))
    if wet_post:                                          # channels end one thin copper floor above the SRAM
        j = tag.index("core") + 1
        wet = np.where(CEN & DIE, H * H / (1 / h_top + dz[j] / 2 / kz[j]), 0.); d[idx[j].ravel()] += wet.ravel()
    side = np.zeros((nz, N, N))
    if ring:                                              # 0.5 mm of edge material (5 W/mK) between HBM and ring
        for i in [i for i, x in enumerate(tag) if x == "hbm"]:
            g = np.where(DIE, H * dz[i] / (1 / ring + 0.5e-3 / 5 + H / 2 / np.where(DIE, kx[i], 1.)), 0.)
            side[i, 34, :] += g[34, :]; side[i, :, 34] += g[:, 34]       # cell 34 is the outermost die cell
        d += side.ravel()
    A = sp.csr_matrix((np.concatenate(v + [d]), (np.concatenate(r + [np.arange(n)]), np.concatenate(c + [np.arange(n)]))), (n, n))
    T, info = sla.cg(A, q.ravel(), rtol=1e-9, maxiter=20000, M=sp.diags(1 / A.diagonal())); assert info == 0
    T = T.reshape(nz, N, N)
    top = (T[-1] * gt).sum() + (T[tag.index("core") + 1] * wet).sum() + (T * side).sum(); bot = (T[0] * gb).sum(); assert abs(top + bot - q.sum()) < 1e-3 * q.sum()
    zz = [i for i, s in enumerate(tag) if s == "hbm"]; hb = T[zz] + t0
    out = {}
    for name, m in (("centre", CEN), ("edge", EDGE), ("corner", CORN)):
        out["hbm_" + name] = float(hb[:, DIE & m].mean())
    s = T[tag.index("sram")] + t0; co = T[tag.index("core")] + t0
    out["hbm_max"] = float(hb[:, DIE].max()) if mode != "deep" else float(hb[:, DIE & ~CEN].max())
    out["sram_max"] = float(s.max()); out["core_max"] = float(co[DIE & (~CEN | solid)].max())
    j = tag.index("hb")                                   # heat crossing the post foot
    out["post_W"] = float(4 * (gz[j - 1] * (T[j - 1] - T[j]))[CEN & DIE].sum()) if mode == "post" and not solid else 0.
    out["bottom_W"] = float(4 * bot); out["total_W"] = float(4 * q.sum())
    return out

CASES = {
    "S0 solid 3x3, no hole":                     dict(solid=True),
    "S1 donut, hole left empty (mold)":          dict(mode="none"),
    "S2 donut + one-piece T cooler on SRAM":     dict(),
    "S3 S2 + insulating layer over HBM":         dict(barrier=True),
    "S4 deep post through SRAM and HBM":         dict(mode="deep"),
    "S5 S2 + cooled underside":                  dict(h_bot=H_TOP),
    "S6 S5 + insulating layer over HBM":         dict(h_bot=H_TOP, barrier=True),
    "S7 S2 + 80 W link heat under the cores":     dict(phy="under cores"),
    "S8 S2 + 80 W link heat under the post":      dict(phy="under post"),
    # water-cooled one-piece block
    "W0 solid 3x3 + microchannel plate":         dict(solid=True, h_top=H_MICRO),
    "W1 T block, microchannels in plate":        dict(h_top=H_MICRO),
    "W2 T block, channels in plate AND post":    dict(h_top=H_MICRO, wet_post=True),
    "W3 W2 with 25 C water":                     dict(h_top=H_MICRO, wet_post=True, t_cool=25.),
    "W4 W2 + water plate under HBM (5e4)":       dict(h_top=H_MICRO, wet_post=True, h_bot=H_TOP),
    "W5 W4 with the 80 W link heat under post":  dict(h_top=H_MICRO, wet_post=True, h_bot=H_TOP, phy="under post"),
    # variant: water ring around the HBM sides
    "R1 S2 + water ring (5e4)":                  dict(ring=5e4),
    "R2 W2 + water ring (2e5)":                  dict(h_top=H_MICRO, wet_post=True, ring=H_MICRO),
    "R1 at 150 W per chiplet":                   dict(ring=5e4, p_core=150.),
    # memory power: a low-power (LPDDR-type) stack, and an HBM working harder
    "M1 W2, memory 10 W per stack":              dict(h_top=H_MICRO, wet_post=True, p_hbm=10.),
    "M2 W2, memory 30 W per stack":              dict(h_top=H_MICRO, wet_post=True, p_hbm=30.),
    "M3 W2, memory 60 W per stack":              dict(h_top=H_MICRO, wet_post=True, p_hbm=60.),
    # half of each core's power in a 3 x 3 mm hot spot: what the SRAM tier changes
    "H1 W2 + hot spots":                         dict(h_top=H_MICRO, wet_post=True, spot=.5),
    "H2 H1 without the SRAM tier":               dict(h_top=H_MICRO, wet_post=True, spot=.5, t_sram=1e-6),
    "H3 H1 with a 0.2 mm SRAM tier":             dict(h_top=H_MICRO, wet_post=True, spot=.5, t_sram=2e-4),
    # the same at 150 W per chiplet (1200 W of cores)
    "S2 at 150 W per chiplet":                   dict(p_core=150.),
    "W0 at 150 W per chiplet":                   dict(solid=True, h_top=H_MICRO, p_core=150.),
    "W2 at 150 W per chiplet":                   dict(h_top=H_MICRO, wet_post=True, p_core=150.),
    "W4 at 150 W per chiplet":                   dict(h_top=H_MICRO, wet_post=True, h_bot=H_TOP, p_core=150.),
}
if __name__ == "__main__":
    res = {k: solve(**v) for k, v in CASES.items()}
    cols = ["core_max", "sram_max", "hbm_max", "hbm_centre", "hbm_edge", "hbm_corner", "post_W", "bottom_W", "total_W"]
    print(f"{'case':42s}" + "".join(f"{c:>11s}" for c in cols))
    for k, r in res.items(): print(f"{k:42s}" + "".join(f"{r[c]:11.1f}" for c in cols))
    if "--json" in sys.argv: json.dump(res, open("thermal_results.json", "w"), indent=1)
