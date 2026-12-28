"""Water in the top plate: heat-transfer coefficient, pressure drop and warming of straight channels on paper.

Fully developed laminar flow in rectangular copper channels. The duct factors are solved here, not looked up.
Left out: losses in the manifolds that feed the zones, uneven flow between channels, entrance effects, clogging.
Run:  python3 water.py          (needs numpy, scipy)
"""
import math
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sla
MU, K_W, RHO, CP = 6.53e-4, 0.631, 992.2, 4179.      # water at 40 C
K_CU = 390.                                          # W/mK
W_CH, W_FIN, H_CH = 50e-6, 50e-6, 300e-6             # channel width, wall between channels, depth [a]
SIDE = 36e-3                                         # heated plate, as in thermal.py
FLOW = 5.                                            # litres per minute, whole plate [a]
HEAT = 480 + 45 + 58 + 9 * 35.4                      # W taken by the water at the 85 C limit
K_ENDS = 1.5                                         # velocity heads lost at each zone's inlet and outlet [a]

def duct(w, h, n=60):
    """Fanning f*Re and Nusselt number (walls at one temperature round the section, uniform heat along the flow)"""
    m = max(n, int(n * h / w / 3)); dx, dy = w / n, h / m
    lap = lambda k, d: sp.diags([np.ones(k - 1), np.r_[-3., -2 * np.ones(k - 2), -3.], np.ones(k - 1)], [-1, 0, 1]) / d ** 2
    A = sla.splu(sp.csc_matrix(sp.kron(lap(n, dx), sp.eye(m)) + sp.kron(sp.eye(n), lap(m, dy))))
    dh = 2 * w * h / (w + h); u = A.solve(-np.ones(n * m)); um = u.mean()
    t = A.solve(-u / um); tb = (t * u).mean() / um                            # heat w*h per unit length leaves through 2(w+h)
    return dh ** 2 / (2 * um), w * h / (2 * (w + h)) * dh / tb

def plate(zones, flow=FLOW):
    """the plate is cut into short parallel zones; each channel is only SIDE/zones long"""
    fre, nu = duct(W_CH, H_CH); dh = 2 * W_CH * H_CH / (W_CH + H_CH); hc = nu * K_W / dh
    ml = H_CH * math.sqrt(2 * hc / (K_CU * W_FIN)); eta = math.tanh(ml) / ml   # walls between channels act as fins
    h = hc * (W_CH + 2 * eta * H_CH) / (W_CH + W_FIN)
    q = flow / 60e3; n = SIDE / (W_CH + W_FIN) * zones; v = q / (n * W_CH * H_CH); re = RHO * v * dh / MU
    dp = 2 * fre * MU * v * (SIDE / zones) / dh ** 2 + K_ENDS * RHO * v ** 2 / 2
    return dict(h=h, fre=fre, nu=nu, v=v, re=re, kpa=dp / 1e3, pump=dp * q)

def warming(heat, flow=FLOW): return heat / (RHO * flow / 60e3 * CP)

if __name__ == "__main__":
    for w, h, a, b in ((1, 1, 14.23, 3.61), (1, 2, 15.55, 4.12)):
        f, nu = duct(w, h); print(f"check, {w}:{h} duct: f Re {f:.2f} (textbook {a}), Nu {nu:.2f} (textbook {b})")
    p = plate(1); print(f"channels {W_CH*1e6:.0f} x {H_CH*1e6:.0f} um: f Re {p['fre']:.2f}, Nu {p['nu']:.2f}, h per plate area {p['h']:.0f} W/m2K")
    for flow, zones in ((FLOW, 1), (1.25, 1), (FLOW, 3), (FLOW, 6), (FLOW, 12)):
        p = plate(zones, flow)
        print(f"{flow:.2f} l/min, {zones:2d} zone(s) of {SIDE*1e3/zones:4.1f} mm: {p['v']:5.2f} m/s, Re {p['re']:4.0f}, {p['kpa']:7.1f} kPa, pump {p['pump']:6.2f} W")
    for q in (705., HEAT): print(f"{q:.0f} W into {FLOW:.0f} l/min warms the water by {warming(q):.1f} C (1.25 l/min: {warming(q, 1.25):.1f} C)")
