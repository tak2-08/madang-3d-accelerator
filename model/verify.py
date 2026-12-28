"""Second opinion on cooling.py, written separately: another way of solving (sweeping the water and the solid in turn, solid by sparse Cholesky-like LU on a coarser
1 mm grid with cells cut to the die edges by area), only the main numbers. Also a hand calculation in one dimension."""
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sla, math
def run(new, p, T=40., q=5., nx=80, ny=36):
    dx, dy = 40e-3 / nx, 36e-3 / ny; xe = np.linspace(-20, 20, nx + 1); ye = np.linspace(-18, 18, ny + 1)
    def frac(a, b, e): return np.clip(np.minimum(e[1:], b) - np.maximum(e[:-1], a), 0, None) / (e[1:] - e[:-1])
    box = lambda x, y: np.outer(frac(*x, xe), frac(*y, ye)); c3 = [(-17.5, -6.5), (-5.5, 5.5), (6.5, 17.5)]; h3 = [(-19.75, -7), (-6.5, 6.5), (7, 19.75)]
    hb = sum(box(a, b) for a in h3 for b in c3); post = box(c3[1], c3[1]); core = sum(box(a, b) for a in c3 for b in c3) - post; A = dx * dy
    blend = lambda a, f: a * f + .8 * (1 - f); O = np.ones((nx, ny)); lay = []
    if new: lay += [(2e-4, 120 * O, 120 * O, 0 * O), (5e-5, blend(5, hb), blend(5, hb), 0 * O)]
    lay += [(1.2e-4, blend(100, hb), blend(7, hb), 9 * p / 6 * hb / hb.sum())] * 6 + [(5e-5, 2 * O, 2 * O, 0 * O)]
    lay += [(1e-4, 120 * O, 120 * O, 45 * O / O.sum() + 58 * core / core.sum() + (.11 * 9 * p * hb / hb.sum() if new else 0))]
    lay += [(1e-5, 2 * core + 5 * post + .8 * (1 - core - post),) * 1 + (2 * core + 5 * post + .8 * (1 - core - post),) + (0 * O,)]
    for i in range(3): k = 120 * core + (5 if i == 0 else 120) * post + .8 * (1 - core - post); lay.append((5e-5, k, k, (480 * core / core.sum()) * (i == 0)))
    k = 5 * core + 120 * post + .8 * (1 - core - post); lay += [(5e-5, k, k, 0 * O), (2e-4, 120 * O, 120 * O, 0 * O)]
    m = len(lay); N = m * nx * ny; I = np.arange(N).reshape(m, nx, ny); rows = []; 
    G = sp.lil_matrix((1, 1)); a_, b_, g_ = [], [], []
    for l, (t, kx, kz, Q) in enumerate(lay):
        a_.append(I[l, 1:].ravel()); b_.append(I[l, :-1].ravel()); g_.append((t * dy / dx / (.5 / kx[1:] + .5 / kx[:-1])).ravel())
        a_.append(I[l, :, 1:].ravel()); b_.append(I[l, :, :-1].ravel()); g_.append((t * dx / dy / (.5 / kx[:, 1:] + .5 / kx[:, :-1])).ravel())
        if l: a_.append(I[l].ravel()); b_.append(I[l - 1].ravel()); g_.append((A / (t / 2 / kz + lay[l - 1][0] / 2 / lay[l - 1][2])).ravel())
    a_, b_, g_ = map(np.concatenate, (a_, b_, g_)); K = sp.coo_matrix((np.r_[g_, g_, -g_, -g_], (np.r_[a_, b_, a_, b_], np.r_[a_, b_, b_, a_])), (N, N)).tocsc()
    # channel film: 50 x 300 um, 50 um walls, silicon; textbook Nu 6.05 with a simple entrance add-on (Hausen form), 4 mm runs, 10 of them
    kf, mu, rho, cp = .631, 6.53e-4, 992.2, 4179.; dh = 2 * 50e-6 * 300e-6 / 350e-6; q_ = {True: (.4 * q, .6 * q), False: (None, q)}[new]; diag = np.zeros(N); films = []
    for face, fl in ((0, q_[0]), (m - 1, q_[1])):
        if fl is None: diag[I[0].ravel()] += A / (1 / 100 + 6e-5 / lay[0][2]).ravel(); continue
        mc = fl / 60e3 * rho * cp; v = fl / 60e3 / 10 / (360 * 1.5e-8); gz = rho * v * dh * dh * cp / kf / 4e-3
        nu = 6.05 + .0668 * gz / (1 + .04 * gz ** (2 / 3)); h = nu * kf / dh; ml = 3e-4 * math.sqrt(2 * h / (120 * 5e-5)); he = h * (50 + 600 * math.tanh(ml) / ml) / 100
        g = A / (1 / he + 1e-4 / 120); diag[I[face].ravel()] += g; films.append((face, g, mc / 10 / ny, he))
    lu = sla.splu((K + sp.diags(diag)).tocsc()); src = np.concatenate([l[3].ravel() for l in lay]); W = [np.zeros((nx, ny)) for _ in films]
    for it in range(60):
        rhs = src.copy()
        for (face, g, mc, _), w in zip(films, W): rhs[I[face].ravel()] += g * w.ravel()
        X = lu.solve(rhs).reshape(m, nx, ny); chg = 0
        for n, (face, g, mc, _) in enumerate(films):
            w = np.zeros((nx, ny)); r = nx // 10
            for s in range(10):
                t = np.zeros(ny); order = range(s * r, (s + 1) * r); order = order if s % 2 else reversed(order)
                for i in order: t = (mc * t + g * X[face, i]) / (mc + g); w[i] = t
            chg = max(chg, abs(w - W[n]).max()); W[n] = w
        if chg < 1e-4: break
    o = 2 if new else 0; return T + X[o:o + 6][:, hb > .5].max(), T + X[-5][core > .5].max(), it, [round(f[3]) for f in films]
if __name__ == "__main__":
    lim = lambda n: (lambda a, b: 30 + (85 - a) * 40 / (b - a))(run(n, 30.)[0], run(n, 70.)[0])
    for n in (False, True): print("new " if n else "base", "at 20 W", run(n, 20.), "at 65.5 W", run(n, 65.52), "W per stack at 85 C", round(lim(n), 1))
    A = 9 * 12.8e-3 * 11e-3; a_core = 8 * 1.21e-4
    for p in (35.4,):    # hand: base design, all heat straight up through the cores' area, water side and spreading ignored
        q = (9 * p + 583) / a_core; print("hand, base: ", {k: round(v, 1) for k, v in dict(hbm=p / (12.8e-3 * 11e-3) * .72e-3 / 2 / 7, bond=9 * p / A * 5e-5 / 2, tim=q * 1e-5, base=q * 2e-4 / 120, film=(9 * p + 583) / 1.44e-3 / 2.2e5, water=(9 * p + 583) / (5 / 60e3 * 992 * 4179) / 2).items()})
