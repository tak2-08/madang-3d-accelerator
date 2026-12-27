"""Yield, silicon and assembly: eight small core dies against two long and two small ones.

Poisson yield Y = exp(-D A). Edge loss of the wafer, test cost and packaging price are left out.
Run:  python3 layout22.py       (standard library only)
"""
from math import exp
SCRIBE = 0.1; LONG = 33. - 2 * SCRIBE        # mm; the exposure field is 33 mm long, 0.1 mm kept free on each side
W = 11.
def row(D, small, long_, bond=.99):
    ys, yl = exp(-D * small / 100), exp(-D * long_ / 100); y1 = exp(-D * long_ / 300)
    harvest = y1 ** 3 + 3 * y1 ** 2 * (1 - y1)                       # at least two of the three cores work
    a8, a22 = 8 * small / ys, 2 * long_ / yl + 2 * small / ys; b8, b22 = bond ** 21, bond ** 17
    return ys, yl, harvest, a8, a22, b8, b22
if __name__ == "__main__":
    L = LONG * W; S = W * W
    print(f"long die {LONG:.1f} x {W:.0f} = {L:.0f} mm2, small die {S:.0f} mm2; core silicon 8 dies {8*S:.0f}, 2+2 {2*L+2*S:.0f} mm2")
    for D in (.05, .1, .2):
        ys, yl, h, a8, a22, b8, b22 = row(D, S, L)
        print(f"D={D:4.2f}/cm2: small {ys:.1%}, long {yl:.1%}, long with 2 of 3 cores good {h:.1%}; wafer silicon per good set {a8:.0f} vs {a22:.0f} mm2 "
              f"(with harvesting {2*L/h+2*S/ys:.0f}); after assembly {a8/b8:.0f} vs {a22/b22:.0f}")
    ys, yl, h, a8, a22, _, _ = row(.1, S, L)
    print(f"assembly at 99 % per part: 21 parts {.99**21:.1%}, 17 parts {.99**17:.1%}; core silicon alone breaks even at {(a8/a22)**(1/4):.1%} per part")
    other = (a22 / .99**17 - a8 / .99**21) / (1 / .99**21 - 1 / .99**17)
    print(f"at 99 % the 2+2 layout wins once the other parts in a stack are worth more than {other:.0f} mm2 of core silicon")
    s2 = (LONG - 2.) / 3 * W; ys = exp(-.1 * s2 / 100)
    print(f"same 32.8 mm length, 1 mm gaps: eight dies of {s2:.0f} mm2, total {8*s2:.0f} mm2, yield {ys:.1%}; 2+2 total {2*L+2*S:.0f} mm2 (+{(2*L+2*S)/(8*s2)-1:.0%})")
