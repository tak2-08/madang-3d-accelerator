"""Toy DC voltage-drop model: a 36 x 36 mm copper sheet fed only from its four sides.

Compares a solid 3x3 core layout with the 8-core ring, and low-voltage with higher-voltage side feeding.
Contacts and vertical columns are ideal (zero resistance), so real drops would be larger.
Run:  python3 power.py          (needs numpy, scipy)
"""
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sla
N = 144; S = 36e-3; H = S / N
RHO = 1.72e-8; T_CU = 20e-6                 # copper; 20 um of total power metal per rail (assumption)
RS = RHO / T_CU
P_CORE = 60.                                # W per chiplet (assumption)
c = (np.arange(N) + .5) * H; X, Y = np.meshgrid(c, c, indexing="ij")
on = lambda a: (a % 12e-3 > .5e-3) & (a % 12e-3 < 11.5e-3)
DIE = on(X) & on(Y); CEN = (abs(X - S / 2) < 6e-3) & (abs(Y - S / 2) < 6e-3)

def drop(volt, solid, p_core=P_CORE, sides=4):
    """worst-point round-trip drop [V]; the sheet has a hole in the ring case"""
    metal = np.ones_like(DIE) if solid else ~CEN
    load = DIE if solid else DIE & ~CEN
    I = np.where(load, p_core / volt / (121e-6) * H * H, 0.)
    g = 1 / RS; n = N * N; idx = np.arange(n).reshape(N, N); d = np.zeros(n); r, k, v = [], [], []
    for a, b, m in ((idx[1:], idx[:-1], metal[1:] & metal[:-1]), (idx[:, 1:], idx[:, :-1], metal[:, 1:] & metal[:, :-1])):
        a, b = a[m], b[m]; r += [a, b]; k += [b, a]; v += [np.full(a.size, -g)] * 2
        np.add.at(d, a, g); np.add.at(d, b, g)
    for e in (idx[0], idx[-1], idx[:, 0], idx[:, -1])[:sides]: np.add.at(d, e, 2 * g)   # fed sides at 0 V
    d[~metal.ravel()] = 1.
    A = sp.csc_matrix((np.concatenate(v + [d]), (np.concatenate(r + [np.arange(n)]), np.concatenate(k + [np.arange(n)]))), (n, n))
    U = sla.spsolve(A, I.ravel()).reshape(N, N)
    return 2 * U[load].max()

if __name__ == "__main__":
    for volt in (0.75, 6.0, 12.0, 48.0):
        s, r = drop(volt, True), drop(volt, False)
        print(f"{volt:5.2f} V feed: solid 3x3 {s*1e3:7.2f} mV ({s/volt*100:6.2f} %)   ring {r*1e3:7.2f} mV ({r/volt*100:6.2f} %)   ring/solid {r/s:.2f}")
    s, e, r = drop(.75, True), drop(.75, True, P_CORE * 8 / 9), drop(.75, False)
    print(f"0.75 V, split of the gain: solid, 9 x 60 W {s*1e3:.1f} mV -> solid at the ring's total power {e*1e3:.1f} mV -> ring, 8 x 60 W {r*1e3:.1f} mV")
    print("ring fed from two opposite sides only: " + ", ".join(f"{v} V {drop(v, False, sides=2)*1e3:.2f} mV ({drop(v, False, sides=2)/v:.2%})" for v in (.75, 6.)))
