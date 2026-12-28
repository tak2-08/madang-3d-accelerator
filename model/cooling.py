"""Water cooling of MADANG worked out from drawings: channel sizes, flow split, water warming along the way, and the solid it cools, in one solve.

Whole package (no symmetry), base design and improved design. Marks: [s] from a public source listed in the text, [a] our assumption.
Run:  python3 cooling.py        checks only (Tuckerman and Pease 1981, IBM 2007, textbook ducts, energy, grid)
"""
import math, functools
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sla
from scipy.optimize import linprog
FULL = 4.0 * 8 * 3.44 / 1.4 / 1.2                       # W per HBM4E stack at 4.0 TB/s, as in variants.py
SI, MOLD, TIMK, BONDK = 120., .8, 5., 2.
HX = [(-19.75, -7.), (-6.5, 6.5), (7., 19.75)]; HY = [(-17.5, -6.5), (-5.5, 5.5), (6.5, 17.5)]
STACKS = [(i, j) for i in range(3) for j in range(3)]; CX = CY = [(-17.5, -6.5), (-5.5, 5.5), (6.5, 17.5)]
LX, LY = 40., 36.                                       # mm, cooled outline used for both designs

# ---- coolers. c, w, d: channel width, wall, depth; base: metal under the channels (m); k: W/mK ----
COOLERS = {
    "cu_skived": dict(c=100e-6, w=100e-6, d=1.0e-3, base=.5e-3, k=390.),   # skived fins: 0.1 mm is common, 0.05 mm is the front edge [s]
    "cu_skived50": dict(c=50e-6, w=50e-6, d=1.0e-3, base=.5e-3, k=390.),
    "cu_print": dict(c=99e-6, w=66e-6, d=.6e-3, base=.3e-3, k=390.),       # electrochemical printing: 33 um pixels [s], so 3 and 2 pixels; depth [a]
    "cu_print66": dict(c=66e-6, w=66e-6, d=.4e-3, base=.3e-3, k=390.),
    "si_50": dict(c=50e-6, w=50e-6, d=.30e-3, base=.2e-3, k=SI),           # deep-etched silicon, as tested in 1981 [s]
    "si_80": dict(c=80e-6, w=40e-6, d=.40e-3, base=.2e-3, k=SI),
    "published": dict(c=50e-6, w=50e-6, d=.30e-3, base=2e-3, k=390.),      # what water.py assumed, with the 2 mm of solid copper of thermal.py
}
def fluid(T, pg=False):
    """mu, k, rho, cp"""
    mu = 2.414e-5 * 10 ** (247.8 / (T + 273.15 - 140)); k = -.7432 + 7.21e-3 * (T + 273.15) - 9.487e-6 * (T + 273.15) ** 2
    rho = 1000 * (1 - (T + 288.9414) / (508929.2 * (T + 68.12963)) * (T - 3.9863) ** 2)
    return (mu * 2.0, k * .78, rho * 1.015, 3900.) if pg else (mu, k, rho, 4180.)     # 25 % propylene glycol, round factors [a]

@functools.lru_cache(None)
def duct(ar, n=24):
    """one rectangular duct, solved once: Fanning f Re, and Nu along x* = x/(Dh Re Pr) for even heating with one wall temperature round the section"""
    w, h = 1., float(ar); m = int(n * max(1, min(ar, 5))); dx, dy = w / n, h / m
    L1 = lambda k, d: sp.diags([np.ones(k - 1), np.r_[-3., -2 * np.ones(k - 2), -3.], np.ones(k - 1)], [-1, 0, 1]) / d ** 2
    L = sp.csc_matrix(sp.kron(L1(n, dx), sp.eye(m)) + sp.kron(sp.eye(n), L1(m, dy)))
    dh = 2 * w * h / (w + h); u = sla.spsolve(L, -np.ones(n * m)); um = u.mean(); fre = dh ** 2 / (2 * um); u = u / um
    wall = -np.asarray(L.sum(1)).ravel()                               # link of each cell to the wall
    xs = np.geomspace(1e-5, 1., 160); T = np.zeros(n * m); nu = []; x0 = 0.; P = 2 * (w + h); q = 1.
    for x in xs:                                                       # u dT/dX = lap T, X = x* dh^2; heat per length q
        dX = (x - x0) * dh ** 2; x0 = x; lu = sla.splu(sp.csc_matrix(sp.diags(u / dX) - L)); a = lu.solve(u / dX * T); b = lu.solve(wall)
        g = lambda t, tw: (wall * (tw - t)).sum() * dx * dy
        ga, gb = -(wall * a).sum() * dx * dy, g(b, 1.); tw = (q - ga) / gb; T = a + b * tw
        tb = (T * u).mean(); nu.append(q / P * dh / (tw - tb))
    return fre, xs, np.array(nu)

def nu_at(ar, xstar): f, xs, nu = duct(round(ar, 3)); return np.interp(np.log(np.maximum(xstar, 1e-5)), np.log(xs), nu)

def hydraulics(c, zones, flow, T, pg=False, man_h=2e-3, length=LX * 1e-3, width=LY * 1e-3, ny=72, manifold=True, K=2.5):
    """zones = 0: one pass from edge to edge. Else the lid holds inlet and outlet ducts in turn, 'zones' of each. Returns flow per y-row, pressures (Pa).
    K: velocity heads lost in entering, developing, turning and leaving a channel [a]."""
    mu, k, rho, cp = fluid(T, pg); ar = c["d"] / c["c"]; dh = 2 * c["c"] * c["d"] / (c["c"] + c["d"]); fre = duct(round(ar, 3))[0]
    Q = flow / 60e3; per = max(1, 2 * zones); seg = length / per; nch = width / ny / (c["c"] + c["w"]); A = c["c"] * c["d"]
    dp = lambda v: 2 * fre * mu * v * seg / dh ** 2 + K * rho * v * v / 2
    v0 = Q / per / (nch * ny * A); base = dp(v0); f = np.ones(ny); pman = 0.
    if zones and manifold:                                             # ducts run along y, fed at one end and emptied at the other (Z), one duct each
        wd = length / per - .4e-3; Ad = wd * man_h; Dd = 2 * wd * man_h / (wd + man_h); arD = max(wd, man_h) / min(wd, man_h); fd = duct(round(arD, 1))[0]
        q1 = Q / zones                                                 # one inlet duct serves two half-zones
        def grad(q):
            v = q / Ad; re = rho * v * Dd / mu; ff = np.where(re < 2300, fd / np.maximum(re, 1e-6), .079 * np.maximum(re, 1.) ** -.25); return 2 * ff * rho * v * v / Dd
        dy = width / ny; m = 1.0 * rho
        for _ in range(200):
            cum = np.cumsum(f) / ny; qi, qo = q1 * (1 - cum + f / ny / 2), q1 * (cum - f / ny / 2)
            pi = -np.cumsum(grad(qi)) * dy - m * ((qi / Ad) ** 2 - (q1 / Ad) ** 2) * .5 ; po = np.cumsum(grad(qo)[::-1])[::-1] * dy + m * ((q1 / Ad) ** 2 - (qo / Ad) ** 2) * .5
            d = pi - po; lo = 0.; g = f * v0; a, b = K * rho / 2, 2 * fre * mu * seg / dh ** 2
            solve_v = lambda C: (-b + np.sqrt(b * b + 4 * a * np.maximum(C + d, 0))) / (2 * a)
            lo, hi = -d.max(), 1e8
            for _ in range(80):
                C = (lo + hi) / 2
                if solve_v(C).mean() > v0: hi = C
                else: lo = C
            new = solve_v(C) / v0
            if abs(new - f).max() < 1e-6: break
            f = .5 * f + .5 * new
        pman = C - base if C > 0 else 0.; total = C
    else: total = base
    re = rho * v0 * dh / mu
    return dict(f=f / f.mean(), dp=total, dp_ch=base, v=v0, re=re, dh=dh, seg=seg, per=per, pump=total * Q, pr=mu * cp / k, ar=ar, k=k, mcp=rho * cp * Q, n_ch=width / (c["c"] + c["w"]) * per)

def h_map(c, hy, nx, ny, per):
    """W/m2K per plate area along the flow, cell by cell, plus flow direction bookkeeping"""
    cells = nx // per; H = np.zeros((nx, ny)); order = np.zeros(nx, int); up = np.full(nx, -1)
    s = (np.arange(cells) + .5) * hy["seg"] / cells
    for p in range(per):
        i0 = p * cells; idx = np.arange(i0, i0 + cells); idx = idx if p % 2 else idx[::-1]      # inlets at odd borders, flow both ways from each
        if per == 1: idx = np.arange(cells)
        up[idx[1:]] = idx[:-1]; order[idx] = np.arange(cells)
    x = s[order][:, None] / (hy["dh"] * hy["re"] * hy["f"][None, :] * hy["pr"]); hc = nu_at(hy["ar"], x) * hy["k"] / hy["dh"]
    ml = c["d"] * np.sqrt(2 * hc / (c["k"] * c["w"])); eta = np.tanh(ml) / ml
    return hc * (c["c"] + 2 * eta * c["d"]) / (c["c"] + c["w"]), up

class Pack:
    """temperatures as sums: background heat + nine stacks at 1 W each, above the water inlet temperature"""
    def __init__(s, design="base", cooler="si_50", zones=10, flow=5., flow_low=None, T=40., pg=False, step=.5, w_core=480., w_sram=45., w_conv=58., extra=0.,
                 kz=7., share=0., tim=(5e-5, 5.), lowtim=(5e-5, 5.), rim=False, manifold=True, man_h=2e-3, hbm_layers=6, post=True, cooler_low=None):
        new = design == "new"; s.new = new; H = step * 1e-3; nx, ny = round(LX / step), round(LY / step); s.T0 = T
        X, Y = np.meshgrid((np.arange(nx) + .5) * step - LX / 2, (np.arange(ny) + .5) * step - LY / 2, indexing="ij")
        ov = lambda c, lo, hi: np.clip(np.minimum(c + step / 2, hi) - np.maximum(c - step / 2, lo), 0, step) / step        # share of a cell inside
        R = lambda a, b: ov(X, *a) * ov(Y, *b)
        st = [R(HX[i], HY[j]) for i, j in STACKS]; HB = sum(st); CO = sum(R(CX[i], CY[j]) for i, j in STACKS if (i, j) != (1, 1)); PO = R(CX[1], CY[1]) if post else 0 * X
        if rim: PO = PO + ov(np.abs(X), 17.75, 19.75) * ov(Y, -17.5, 17.5)
        mix = lambda *kv: sum(k * v for k, v in kv) + MOLD * (1 - sum(v for _, v in kv)); A = lambda m: m.sum() * H * H; one = np.ones_like(X)
        c = COOLERS[cooler]; cl = COOLERS[cooler_low or cooler]; Z = 0 * X; L = []                      # (dz, kxy, kz, tag, heat background W/m2)
        if new: L += [(cl["base"], cl["k"] * one, cl["k"] * one, "low", Z), (lowtim[0], mix((lowtim[1], HB)), mix((lowtim[1], HB)), "ltim", Z)]
        nl = hbm_layers; L += [(.72e-3 / nl, mix((100., HB)), mix((kz, HB)), "hbm", Z)] * nl
        L += [(2.5e-5, BONDK * one, BONDK * one, "bond", Z)] * 2
        L += [(1e-4, SI * one, SI * one, "sram", w_sram / A(one) + w_conv * CO / A(CO) + extra * HB / A(HB))]
        L += [(1e-5, mix((2., CO), (tim[1], PO)), mix((2., CO), (tim[1], PO)), "hb", Z)]
        for i in range(3): L += [(5e-5, *(2 * [mix((SI, CO), (c["k"] if i else tim[1], PO))]), "core", (w_core * CO / A(CO)) * (i == 0))]
        L += [(tim[0], *(2 * [mix((tim[1], CO), (c["k"], PO))]), "tim", Z), (c["base"], c["k"] * one, c["k"] * one, "base", Z)]
        nz = len(L); n = nx * ny * nz; s.tag = [l[3] for l in L]; idx = np.arange(n).reshape(nz, nx, ny)
        dz = np.array([l[0] for l in L])[:, None, None]; kx, kv, qb = (np.stack([l[i] for l in L]) for i in (1, 2, 4))
        qb = qb * H * H; d = np.zeros(n); r, k, v = [], [], []
        def link(a, b, g):
            a, b, g = a.ravel(), b.ravel(), g.ravel(); r.extend([a, b]); k.extend([b, a]); v.extend([-g, -g]); np.add.at(d, a, g); np.add.at(d, b, g)
        hm = lambda a, b: 2 * a * b / (a + b)
        link(idx[:, 1:], idx[:, :-1], hm(kx[:, 1:], kx[:, :-1]) * dz); link(idx[:, :, 1:], idx[:, :, :-1], hm(kx[:, :, 1:], kx[:, :, :-1]) * dz)
        link(idx[1:], idx[:-1], H * H / (dz[1:] / 2 / kv[1:] + dz[:-1] / 2 / kv[:-1]))
        # water: one unknown per plate cell; heat picked up on the way, upwind
        s.hyd = []; wd = []; wi = n; q_out = []
        plates = [(c, flow, nz - 1)] + ([(cl, flow_low, 0)] if new else [])
        for cc, fl, lay in plates:
            hy = hydraulics(cc, zones, fl, T, pg, man_h=man_h, ny=ny, manifold=manifold); s.hyd.append(hy); hmap, up = h_map(cc, hy, nx, ny, hy["per"])
            g = H * H / (1 / hmap + L[lay][0] / 2 / cc["k"]); a = idx[lay]; w = wi + np.arange(nx * ny).reshape(nx, ny); wi += nx * ny
            np.add.at(d, a.ravel(), g.ravel()); m = np.broadcast_to(hy["mcp"] / hy["per"] * hy["f"] / ny, (nx, ny))
            r += [a.ravel(), w.ravel()]; k += [w.ravel(), a.ravel()]; v += [-g.ravel(), -g.ravel()]; wd.append((g + m).ravel())
            i = np.where(up >= 0)[0]; r.append(w[i].ravel()); k.append(w[up[i]].ravel()); v.append(-m[i].ravel())
            q_out.append((w, m, up)); s.h_mean = float(hmap.mean()) if cc is c else s.h_mean
        if not new: d[idx[0].ravel()] += H * H / (1 / 100. + dz[0] / 2 / kv[0]).ravel()                  # weak path down, to the inlet temperature
        N = wi; D = np.concatenate([d] + wd); AM = sp.csc_matrix((np.concatenate(v + [D]), (np.concatenate(r + [np.arange(N)]), np.concatenate(k + [np.arange(N)]))), (N, N))
        rhs = np.zeros((N, 10)); rhs[:n, 0] = qb.ravel(); hl = [i for i, t in enumerate(s.tag) if t == "hbm"]; f = np.full(nl, (1 - share) / nl)
        q = nl // 6 or 1; f[-q:] += share / q * new; f[:q] += share / q * (not new)                      # base-die share next to the bumps: up in the new design, down in the base
        for j, m in enumerate(st):
            for i, ff in zip(hl, f): rhs[idx[i].ravel(), j + 1] = ff * (m / m.sum()).ravel()
            if new: rhs[idx[s.tag.index("sram")].ravel(), j + 1] += .11 * (m / m.sum()).ravel()       # converters for the HBM, as lossy as those for the cores
        ilu = sla.spilu(AM, drop_tol=1e-4, fill_factor=12); M = sla.LinearOperator(AM.shape, ilu.solve); U = np.zeros_like(rhs)
        for j in range(10):
            U[:, j], info = sla.bicgstab(AM, rhs[:, j], rtol=1e-9, maxiter=2000, M=M); assert info == 0
        s.heat = rhs.sum(0); s.out = [sum((U[w.ravel(), j].reshape(w.shape) * m)[np.isin(np.arange(nx), np.setdiff1d(np.arange(nx), up[up >= 0]))].sum() for w, m, up in q_out) for j in range(10)]
        s.S = U[:n].reshape(nz, nx, ny, 10); s.W = [U[w.ravel()].reshape(nx, ny, 10) for w, _, _ in q_out]; s.st = [m > .5 for m in st]; s.CO = CO > .5
        s.hb = np.stack([s.S[i] for i in hl]); s.nx, s.ny = nx, ny
        s.lines = np.concatenate([s.hb[:, m].reshape(-1, 10) for m in s.st])                              # every HBM cell
    def peak(s, p, T=None):
        p = np.r_[1., np.broadcast_to(p, 9)]; T = s.T0 if T is None else T; g = lambda tag, m: max((s.S[i] @ p)[m].max() for i, t in enumerate(s.tag) if t == tag) + T
        return dict(hbm=(s.lines @ p).max() + T, stacks=[float((s.hb[:, m] @ p).max() + T) for m in s.st], core=g("core", s.CO), sram=g("sram", s.CO | True),
                    water=[float((w @ p).max() + T) for w in s.W], total=float(s.heat @ p), taken=[float(np.dot(s.out, p))])
    def even(s, T=None, goal=85.):
        """same power in every stack"""
        T = s.T0 if T is None else T; return float(min(FULL, ((goal - T - s.lines[:, 0]) / s.lines[:, 1:].sum(1)).min()))
    def own(s, T=None, goal=85.):
        """each stack up to the limit, most power in all"""
        T = s.T0 if T is None else T; top = np.unique(np.concatenate([np.argsort(-(s.lines @ np.r_[1., x]))[:400] for x in list(np.eye(9) * 60 + 5) + [np.full(9, 30.)]]))
        r = linprog(-np.ones(9), A_ub=s.lines[top, 1:], b_ub=goal - T - s.lines[top, 0], bounds=[(0, FULL)] * 9); return r.x if r.success else np.zeros(9)

if __name__ == "__main__":
    f, xs, nu = duct(6.); print(f"6:1 duct f Re {f:.2f} (textbook 19.70), Nu far down {nu[-1]:.2f} (textbook 6.05)")
    # Tuckerman and Pease 1981, experiment 3: 50 um channels, 302 deep, 1 x 1 cm, 8.6 cm3/s, 23 C water: 0.090 C/W, 31 psi = 214 kPa
    def chip(c, flow, length, width, per, T, under):
        hy = hydraulics(c, 0, flow / per, T, length=length / per, width=width); mc = hy["mcp"] * per; x = length / per / (hy["dh"] * hy["re"] * hy["pr"])
        h = nu_at(hy["ar"], x) * hy["k"] / hy["dh"]; ml = c["d"] * math.sqrt(2 * h / (c["k"] * c["w"])); he = h * (c["c"] + 2 * math.tanh(ml) / ml * c["d"]) / (c["c"] + c["w"])
        A = length * width; return dict(R=A / mc + 1 / he + under, kpa=hy["dp"] / 1e3, h=he, conv=1 / he, warm=A / mc, re=hy["re"])
    for Tm in (23, 60):
        r = chip(dict(c=50e-6, w=50e-6, d=302e-6, k=148.), 8.6 * .06, .01, .01, 1, Tm, 98e-6 / 148); print(f"1981 test, water properties at {Tm} C: {r['R']*1e4:.3f} C cm2/W (measured 0.090), {r['kpa']:.0f} kPa (measured 214), Re {r['re']:.0f}")
