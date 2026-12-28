"""Heat check of the candidate fixes for MADANG. Same method, materials and footprint as variants.py, with more knobs.

Run:  python3 improved.py       (needs numpy, scipy and the published model files beside it; several minutes)
"""
import json, sys
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sla
import thermal as t
from variants import NEW, EIGHT, PJ
H = 0.25e-3
EX, EY = 19.75, 17.5
FULL = 4.0 * 8 * PJ["HBM4E"]                      # W per HBM4E stack at 4.0 TB/s
CLASSES = ("centre", "side_x", "side_y", "corner")   # one, two, two and four stacks; side_x lies along the long axis of the HBM

def solve(w_hbm=20., w_core=480., w_sram=45., w_conv=58., w_phy=0., w_conv_hbm=0., order="base", low=False, rim="", fins=0., tim=(5e-5, 5.),
          low_tim=(5e-5, 5.), base_share=0., base_top=False, conv_at="cores", hbm_kz=7., bond=(5e-5, 2.), h=t.H_MICRO, h_low=None, full=False):
    """w_hbm: W per stack, a number or a dict by class. low: a second water plate under the HBM. rim: 'x' = cooler edge on the SRAM ledge.
    fins: width in mm of cooler ribs standing in the gaps between cores. base_share: part of the HBM heat made in the slice next to its bumps
    (base_top: that slice faces the SRAM tier). w_phy: links to the HBM in the SRAM tier, over the stacks. w_conv_hbm: converters feeding the HBM, same place.
    order: 'base' = HBM, SRAM, cores; 'hbm_top' = cores, SRAM, HBM with the T block on the HBM."""
    LX, LY = EX + .5, EY + .5; nx, ny = round(LX / .25), round(LY / .25)
    X, Y = np.meshgrid((np.arange(nx) + .5) * .25, (np.arange(ny) + .5) * .25, indexing="ij")
    R = lambda a, b, c, d: (X > a) & (X < b) & (Y > c) & (Y < d)
    hx, hy = NEW["hx"], NEW["hy"]
    cls = {"centre": R(*hx[0], *hy[0]), "side_x": R(*hx[1], *hy[0]), "side_y": R(*hx[0], *hy[1]), "corner": R(*hx[1], *hy[1])}
    num = dict(centre=1, side_x=2, side_y=2, corner=4); HB = np.any(list(cls.values()), 0)
    A = lambda m: 4 * m.sum() * H * H
    p = w_hbm if isinstance(w_hbm, dict) else dict.fromkeys(CLASSES, w_hbm)
    qh = sum(np.where(cls[c], p[c] * num[c] / A(cls[c]), 0.) for c in CLASSES)              # W/m2
    CO = np.any([R(*r) for r in EIGHT["core"]], 0); PC = R(0, 5.5, 0, 5.5)
    if "x" in rim: PC = PC | R(17.75, EX, 0, EY)
    if fins: PC = PC | (~CO & ((abs(X - 6) < fins / 2) | (abs(Y - 6) < fins / 2)) & (X < 17.5) & (Y < 17.5))
    M = t.MOLD; Z = 0 * X; hbmL, mid, top, lowL = [], [], [], []
    kxy, kz = np.where(HB, 100., M), np.where(HB, hbm_kz, M); w6 = np.full(6, (1 - base_share) / 6)
    w6[-1 if base_top else 0] += base_share
    for f in w6: hbmL.append((t.HBM_H / 6, kxy, kz, qh * f / (t.HBM_H / 6), "hbm"))
    kb = np.full_like(X, bond[1]); bondL = [(bond[0] / 2, kb, kb, Z, "bond")] * 2
    k = np.full_like(X, t.SI); where = CO if conv_at == "cores" else PC
    qs = w_sram / A(np.ones_like(CO)) + np.where(where, w_conv / A(where), 0.) + np.where(HB, (w_phy + w_conv_hbm) / A(HB), 0.)
    sramL = [(1e-4, k, k, qs / 1e-4, "sram")]
    put = lambda c, q: np.where(PC, q, np.where(CO, c, M))
    k = put(2., tim[1]); hbL = [(1e-5, k, k, Z, "hb")]; coreL = []
    for i in range(3):
        k = put(t.SI, t.CU if i else tim[1]); coreL.append((5e-5, k, k, np.where(CO, w_core / A(CO) / 5e-5, 0.) * (i == 0), "core"))
    k = put(tim[1], t.CU); timL = [(tim[0], k, k, Z, "tim")]
    k = np.full_like(X, t.CU); plate = [(5e-4, k, k, Z, "plate")] * 4
    if order == "base":
        kt = np.where(HB, low_tim[1], M); L = (plate + [(low_tim[0], kt, kt, Z, "ltim")] if low else []) + hbmL + bondL + sramL + hbL + coreL + timL + plate
    else:                                                # cores at the bottom, HBM on top, no post; lower plate optional
        c2 = np.where(CO, t.SI, M); b2 = np.where(CO, 2., M); kt = np.where(CO, tim[1], M); ht = np.where(HB, tim[1], M)
        L = ((plate + [(tim[0], kt, kt, Z, "ltim")] if low else []) + [(5e-5, c2, c2, np.where(CO, w_core / A(CO) / 5e-5, 0.) * (i == 2), "core") for i in range(3)]
             + [(1e-5, b2, b2, Z, "hb")] + sramL + bondL + hbmL + [(tim[0], ht, ht, Z, "tim")] + plate)
        PC = np.zeros_like(PC)
    nz = len(L); n = nx * ny * nz; idx = np.arange(n).reshape(nz, nx, ny)
    dz = np.array([l[0] for l in L])[:, None, None]; kx, kv, q = (np.stack([l[i] for l in L]) for i in (1, 2, 3)); q = q * dz * H * H
    d = np.zeros(n); r, c, v = [], [], []
    def link(a, b, g):
        a, b, g = a.ravel(), b.ravel(), g.ravel(); r.extend([a, b]); c.extend([b, a]); v.extend([-g, -g]); np.add.at(d, a, g); np.add.at(d, b, g)
    hm = lambda a, b: 2 * a * b / (a + b)
    link(idx[:, 1:], idx[:, :-1], hm(kx[:, 1:], kx[:, :-1]) * dz); link(idx[:, :, 1:], idx[:, :, :-1], hm(kx[:, :, 1:], kx[:, :, :-1]) * dz)
    link(idx[1:], idx[:-1], H * H / (dz[1:] / 2 / kv[1:] + dz[:-1] / 2 / kv[:-1]))
    hb = (h if h_low is None else h_low) if low else t.H_WEAK
    gt = H * H / (1 / h + dz[-1] / 2 / kv[-1]); gb = H * H / (1 / hb + dz[0] / 2 / kv[0])
    d[idx[-1].ravel()] += gt.ravel(); d[idx[0].ravel()] += gb.ravel()
    tag = [l[4] for l in L]; j = tag.index("core") + 1; gw = np.where(PC, H * H / (1 / h + dz[j] / 2 / kv[j]), 0.); d[idx[j].ravel()] += gw.ravel()
    Am = sp.csr_matrix((np.concatenate(v + [d]), (np.concatenate(r + [np.arange(n)]), np.concatenate(c + [np.arange(n)]))), (n, n))
    T, info = sla.cg(Am, q.ravel(), rtol=1e-9, maxiter=30000, M=sp.diags(1 / Am.diagonal())); assert info == 0
    T = T.reshape(nz, nx, ny); bot = 4 * (T[0] * gb).sum(); up = 4 * ((T[-1] * gt).sum() + (T[j] * gw).sum())
    assert abs(bot + up - 4 * q.sum()) < 1e-3 * 4 * q.sum()
    hz = np.stack([T[i] for i, s in enumerate(tag) if s == "hbm"]) + t.T_COOL
    out = dict(hbm=float(hz[:, HB].max()), sram=float(T[tag.index("sram")].max() + t.T_COOL), core=float(max(T[i][CO].max() for i, s in enumerate(tag) if s == "core") + t.T_COOL),
               down_W=float(bot), total_W=float(4 * q.sum()))
    out.update({c: float(hz[:, cls[c]].max()) for c in CLASSES})
    return out if full else {a: round(b, 1) for a, b in out.items()}

def limit(goal=85., **k):
    a, b = (solve(w_hbm=x, full=True, **k)["hbm"] for x in (30., 90.)); return 30 + (goal - a) * 60 / (b - a)
