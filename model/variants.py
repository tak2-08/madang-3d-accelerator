"""Thermal check of the variants in the long post: the 2+2 die layout, the ledge, HBM generations, a purpose-built memory.

Same physics and material values as thermal.py, but with free rectangles, so the layers need not share one outline.
Quarter model, 0.25 mm cells. Lengths in mm, origin at the package centre.
Run:  python3 variants.py       (needs numpy, scipy; about three minutes)
"""
import json, sys
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sla
import thermal as t
H = 0.25e-3
OLD = dict(hx=[(0, 5.5), (6.5, 17.5)], hy=[(0, 5.5), (6.5, 17.5)])     # 11 x 11 mm stacks on a 12 mm pitch
NEW = dict(hx=[(0, 6.5), (7., 19.75)], hy=[(0, 5.5), (6.5, 17.5)])     # HBM4-class footprint, about 12.8 x 11 mm
EIGHT = dict(core=[(6.5, 17.5, 0, 5.5), (0, 5.5, 6.5, 17.5), (6.5, 17.5, 6.5, 17.5)], post=(5.5, 5.5))
# long die: 32.8 x 11 mm along y (drawn as 33.0 on this grid); small die 11 x 11 mm, moved in to the ends of the long one
TWO2 = dict(core=[(6.5, 17.5, 0, 16.5), (0, 5.5, 5.5, 16.5)], post=(5.5, 4.5))

def solve(fp, lay, w_core=480., w_sram=45., w_conv=0., w_hbm=20., hbm_h=t.HBM_H, hbm_kz=7., bond=(0.05e-3, 2.), cap="", column=False,
          h=t.H_MICRO, h_bot=t.H_WEAK, wet=True):
    """w_core, w_sram: total W. w_conv: total W lost in the last voltage converters, in the SRAM tier right under the cores. w_hbm: W per stack. cap: 'x','y','xy' = cooler rim stepping down to the SRAM ledge on those sides.
    column: copper column in place of the centre stack."""
    ex, ey = fp["hx"][-1][1], fp["hy"][-1][1]
    LX, LY = max(ex, 17.5) + .5, max(ey, 17.5) + .5
    nx, ny = round(LX / .25), round(LY / .25)
    X, Y = np.meshgrid((np.arange(nx) + .5) * .25, (np.arange(ny) + .5) * .25, indexing="ij")
    R = lambda a, b, c, d: (X > a) & (X < b) & (Y > c) & (Y < d)
    hb = [R(*a, *b) for a in fp["hx"] for b in fp["hy"]]; HB = np.any(hb, 0); cen = hb[0]
    CO = np.any([R(*r) for r in lay["core"]], 0); PO = R(0, lay["post"][0], 0, lay["post"][1])
    cx, cy = max(r[1] for r in lay["core"]), max(r[3] for r in lay["core"])
    CAP = np.zeros_like(CO)
    if "x" in cap: CAP |= R(cx + .25, ex, 0, ey)
    if "y" in cap: CAP |= R(0, ex, cy + .25, ey)
    PC = PO | CAP; A = lambda m: 4 * m.sum() * H * H
    M = t.MOLD; Lr = []; add = lambda th, kx, kz, q, tag: Lr.append((th, kx, kz, q, tag))
    n_st = 8 if column else 9
    HQ = HB & ~cen if column else HB
    kxy = np.where(HB, 100., M); kz = np.where(HB, hbm_kz, M)
    if column: kxy = np.where(cen, t.CU, kxy); kz = np.where(cen, t.CU, kz)
    for _ in range(6): add(hbm_h / 6, kxy, kz, np.where(HQ, w_hbm * n_st / A(HQ) / hbm_h, 0.), "hbm")
    k = np.full_like(X, bond[1])
    for _ in range(2): add(bond[0] / 2, k, k, 0 * X, "bond")
    k = np.full_like(X, t.SI); add(1e-4, k, k, w_sram / A(np.ones_like(CO)) / 1e-4 + np.where(CO, w_conv / A(CO) / 1e-4, 0.), "sram")
    put = lambda c, p: np.where(PC, p, np.where(CO, c, M))
    k = put(2., t.TIM); add(1e-5, k, k, 0 * X, "hb")
    for i in range(3):
        k = put(t.SI, t.CU if i else t.TIM); add(5e-5, k, k, np.where(CO, w_core / A(CO) / 5e-5, 0.) * (i == 0), "core")
    k = put(t.TIM, t.CU); add(5e-5, k, k, 0 * X, "tim")
    k = np.full_like(X, t.CU)
    for _ in range(4): add(5e-4, k, k, 0 * X, "plate")
    nz = len(Lr); n = nx * ny * nz; idx = np.arange(n).reshape(nz, nx, ny)
    dz = np.array([l[0] for l in Lr])[:, None, None]; kx, kz, q = (np.stack([l[i] for l in Lr]) for i in (1, 2, 3))
    q = q * dz * H * H; d = np.zeros(n); r, c, v = [], [], []
    def link(a, b, g):
        a, b, g = a.ravel(), b.ravel(), g.ravel(); r.extend([a, b]); c.extend([b, a]); v.extend([-g, -g]); np.add.at(d, a, g); np.add.at(d, b, g)
    hm = lambda a, b: 2 * a * b / (a + b)
    link(idx[:, 1:], idx[:, :-1], hm(kx[:, 1:], kx[:, :-1]) * dz); link(idx[:, :, 1:], idx[:, :, :-1], hm(kx[:, :, 1:], kx[:, :, :-1]) * dz)
    link(idx[1:], idx[:-1], H * H / (dz[1:] / 2 / kz[1:] + dz[:-1] / 2 / kz[:-1]))
    gt = H * H / (1 / h + dz[-1] / 2 / kz[-1]); gb = H * H / (1 / h_bot + dz[0] / 2 / kz[0])
    d[idx[-1].ravel()] += gt.ravel(); d[idx[0].ravel()] += gb.ravel()
    tag = [l[4] for l in Lr]; j = tag.index("core") + 1
    gw = np.where(PC, H * H / (1 / h + dz[j] / 2 / kz[j]), 0.) * wet; d[idx[j].ravel()] += gw.ravel()
    Am = sp.csr_matrix((np.concatenate(v + [d]), (np.concatenate(r + [np.arange(n)]), np.concatenate(c + [np.arange(n)]))), (n, n))
    T, info = sla.cg(Am, q.ravel(), rtol=1e-8, maxiter=30000, M=sp.diags(1 / Am.diagonal())); assert info == 0
    T = T.reshape(nz, nx, ny); out = (T[-1] * gt).sum() + (T[0] * gb).sum() + (T[j] * gw).sum(); assert abs(out - q.sum()) < 1e-3 * q.sum()
    hz = np.stack([T[i] for i, s in enumerate(tag) if s == "hbm"]) + t.T_COOL
    return dict(hbm=round(float(hz[:, HQ].max()), 1), sram=round(float(T[tag.index("sram")].max() + t.T_COOL), 1),
                core=round(float(T[tag.index("core")][CO].max() + t.T_COOL), 1), core_area=round(A(CO) * 1e6), cap_area=round(A(CAP) * 1e6))

# full-speed W per stack = TB/s x 8 x pJ/bit. 3.44 pJ/bit for HBM3E [arXiv 2602.18568]; the later ones are derived from the
# makers' relative claims (HBM4: over 40 % better than HBM3E, HBM4E: over 20 % better than HBM4), read as 1/1.4 and 1/1.2.
PJ = {"HBM3E": 3.44, "HBM4": 3.44 / 1.4, "HBM4E": 3.44 / 1.4 / 1.2}; TBS = {"HBM3E": 1.2, "HBM4": 2.0, "HBM4E": 4.0}

if __name__ == "__main__":
    res = {}
    def go(name, *a, **k): res[name] = solve(*a, **k); print(f"{name:58s}", res[name], flush=True)
    go("A0 thermal.py base case, repeated", OLD, EIGHT)
    go("A1 2+2 dies, same HBM", OLD, TWO2)
    go("B0 8 dies on HBM4-size stacks", NEW, EIGHT); go("B1 2+2 dies on HBM4-size stacks", NEW, TWO2)
    for c in ("x", "y", "xy"): go(f"C 2+2, cooler rim on the ledge, sides {c}", NEW, TWO2, cap=c)
    go("C 8 dies, cooler rim on the ledge, sides x", NEW, EIGHT, cap="x")
    # sections A to C and E compare structures without the converter loss; D and the 85 C limits include it (58 W at 90 % efficiency)
    CONV = dict(w_conv=58.)
    go("B2 8 dies on HBM4-size stacks, with converter loss", NEW, EIGHT, **CONV)
    for g in PJ:
        w = TBS[g] * 8 * PJ[g]; go(f"D {g} full speed, {w:.0f} W per stack", OLD if g == "HBM3E" else NEW, EIGHT, w_hbm=w, **CONV)
    go("D 100 W per stack (HBM5-class projection)", NEW, EIGHT, w_hbm=100., **CONV)
    def limit(**k):
        a, b = (solve(NEW, EIGHT, w_hbm=x, **k)["hbm"] for x in (30., 90.)); return 30 + (85 - a) * 60 / (b - a)
    L = res["W per stack at 85 C"] = {}
    for name, k in (("base", CONV), ("rim", dict(cap="x", **CONV)), ("base, converter loss over the whole SRAM tier", dict(w_sram=103.)),
                    ("base, converter loss in the core layer", dict(w_core=538.)), ("base, no converter loss", {})):
        L[name] = round(limit(**k), 1); print("W per stack at 85 C,", name, L[name], ", ".join(f"{g} {L[name] / 8 / PJ[g]:.2f} TB/s" for g in ("HBM4", "HBM4E")), flush=True)
    thin = dict(hbm_h=0.30e-3, bond=(0.01e-3, 2.))
    for w in (20., 40.):
        go(f"E standard stack, {w:.0f} W", NEW, EIGHT, w_hbm=w)
        go(f"E thin stack, no base die, {w:.0f} W", NEW, EIGHT, w_hbm=w, **thin)
        go(f"E thin stack + copper column in the centre, {w:.0f} W", NEW, EIGHT, w_hbm=w * 9 / 8, column=True, **thin)
        go(f"E standard stack + rim x, {w:.0f} W", NEW, EIGHT, w_hbm=w, cap="x")
        go(f"E thin stack + rim x, {w:.0f} W", NEW, EIGHT, w_hbm=w, cap="x", **thin)
        go(f"E thin stack + column + rim x, {w:.0f} W", NEW, EIGHT, w_hbm=w * 9 / 8, column=True, cap="x", **thin)
    L["thin stack + rim"] = round(limit(cap="x", **thin, **CONV), 1); print("thin stack + rim, W per stack at 85 C:", L["thin stack + rim"])
    go("check: base case at its limit", NEW, EIGHT, w_hbm=L["base"], **CONV)
    if "--json" in sys.argv: json.dump(res, open("variants_results.json", "w"), indent=1)
