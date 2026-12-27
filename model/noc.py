"""Core-to-core delay and energy: a small count over routes, for the 8-die ring and the 2+2 layout.

No congestion, no protocol overhead, one message at a time. Inputs are sourced (S) or assumed (A), as listed in the long post.
Run:  python3 noc.py            (standard library only)
"""
import heapq, itertools, math
PITCH = 12.                                   # mm between core centres
WIRE, ROUTER = 0.10, 1.0                      # ns/mm (A), ns per router: 2 cycles at 2 GHz (A)
D2D = 2.0                                     # ns per die crossing: UCIe target, Tx + Rx under 2 ns (S)
VERT = 0.4                                    # ns per hybrid-bonded step up or down (A, from +4 cycles round trip in V-Cache)
SRAM = 3.6                                    # ns per bank access, Telum II 36 MB slice (S)
HBM = 344.                                    # ns, HBM3 pointer chase seen by a GPU, whole path (S)
E_WIRE, E_D2D, E_VERT, E_SRAM, E_HBM = 0.10, 0.25, 0.05, 1.6, 3.44     # pJ/bit/mm, then pJ/bit

CORES = [p for p in itertools.product(range(3), range(3)) if p != (1, 1)]
def die(layout, p):
    if layout == "solid": return 0
    if layout == "8": return p
    return ("L", p[0]) if p[0] != 1 else ("S", p[1])                     # 2+2: columns 0 and 2 are the long dies

def graph(layout, sram):
    g = {}
    def add(a, b, ns, pj): g.setdefault(a, []).append((b, ns, pj)); g.setdefault(b, []).append((a, ns, pj))
    hop, e = PITCH * WIRE + ROUTER, PITCH * E_WIRE
    P = list(itertools.product(range(3), range(3)))
    for a, b in itertools.combinations(P, 2):
        if abs(a[0] - b[0]) + abs(a[1] - b[1]) != 1: continue
        if (1, 1) not in (a, b):
            x = die(layout, a) != die(layout, b); add(("c", a), ("c", b), hop + D2D * x, e + E_D2D * x)
    if sram:
        # four SRAM tiles, split along both centre lines. A node is (tile, cell); an edge cell belongs to two tiles, the centre to four.
        half = lambda v: (0, 1) if v == 1 else (v // 2,)
        for t in itertools.product((0, 1), (0, 1)):
            C = [p for p in P if t[0] in half(p[0]) and t[1] in half(p[1])]
            for p, q in itertools.combinations(C, 2):
                if abs(p[0] - q[0]) + abs(p[1] - q[1]) == 1: add(("s", t, p), ("s", t, q), hop, e)
            for p in C:
                if p != (1, 1): add(("c", p), ("s", t, p), VERT, E_VERT)     # the core above an edge cell bridges the seam
        for t, u in (((0, 0), (1, 0)), ((0, 1), (1, 1)), ((0, 0), (0, 1)), ((1, 0), (1, 1))):
            add(("s", t, (1, 1)), ("s", u, (1, 1)), D2D, E_D2D)              # no core above the centre: a tile-to-tile link
    return g

def best(g, a, b):
    q = [(0., 0., a, 0)]; seen = set()
    while q:
        ns, pj, u, h = heapq.heappop(q)
        if u == b: return ns, pj, h
        if u in seen: continue
        seen.add(u)
        for v, n, e in g[u]: heapq.heappush(q, (ns + n, pj + e, v, h + 1))

def hops(nodes, edges_ok):
    tot = []
    for a, b in itertools.combinations(CORES if nodes == 8 else list(itertools.product(range(3), range(3))), 2):
        q, seen = [(0, a)], {a}
        for d, u in q:
            if u == b: tot.append(d); break
            for v in ((u[0] + 1, u[1]), (u[0] - 1, u[1]), (u[0], u[1] + 1), (u[0], u[1] - 1)):
                if v in seen or not (0 <= v[0] < 3 and 0 <= v[1] < 3) or (v == (1, 1) and not edges_ok): continue
                seen.add(v); q.append((d + 1, v))
    return sum(tot), len(tot)

if __name__ == "__main__":
    for name, n, ok in (("solid 3x3, 9 cores", 9, True), ("ring, 8 cores", 8, False), ("ring + route under the post", 8, True)):
        s, k = hops(n, ok); print(f"{name:32s} average hops {s}/{k} = {s/k:.2f}")
    print()
    for lay in ("8", "2+2"):
        for sram in (False, True):
            g = graph(lay, sram); r = [best(g, ("c", a), ("c", b)) for a, b in itertools.combinations(CORES, 2)]
            opp = [best(g, ("c", a), ("c", b))[0] for a, b in (((0, 1), (2, 1)), ((1, 0), (1, 2)))]
            print(f"{lay:4s} SRAM-layer network {'yes' if sram else 'no ':3s}: average {sum(x[0] for x in r)/28:5.2f} ns, worst {max(x[0] for x in r):5.2f} ns, "
                  f"energy {sum(x[1] for x in r)/28:4.2f} pJ/bit, opposite edges {opp[0]:.1f} / {opp[1]:.1f} ns")
    hop = PITCH * WIRE + ROUTER
    print(f"\nneighbour, direct link across dies {hop + D2D:.1f} ns; along the SRAM layer {hop + 2*VERT:.1f} ns; "
          f"through a shared bank (write + read) {hop + 2*VERT + 2*SRAM:.1f} ns; HBM about {HBM:.0f} ns")
    mc = 7 * PITCH * E_WIRE                                                 # a tree that visits the other seven cores
    print(f"one block read by 8 cores: 8 HBM reads {8*E_HBM:.1f} pJ/bit; one read, one SRAM write and read, one tree {E_HBM + 2*E_SRAM + mc + 8*E_VERT:.1f} pJ/bit")
