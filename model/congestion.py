"""Queueing on the core-to-core network of noc.py: how much delay grows with traffic, and where it fills up.

Every cell boundary carries BW in each direction [a]; the boundaries next to the centre are shared by two SRAM tiles, half each.
Steps up and down between tiers are taken as wide enough never to queue. Traffic between cores is random and even.
Left out: SRAM bank conflicts, protocol overhead, bursts, limited buffers. Real networks fill up earlier.
Run:  python3 congestion.py     (standard library only, about a minute)
"""
import heapq, itertools, random
from noc import graph, CORES, VERT
BW, PKT = 2.0, 256.                          # TB/s per cell boundary and direction [a]; bytes per packet [a]
HBM_MID = 2.19                               # TB/s of the HBM stack under the hole, which has no core above it
CENTRE = [("s", t, (1, 1)) for t in itertools.product((0, 1), (0, 1))]

def cap(u, v):
    if u[0] != v[0]: return None                                     # up or down between tiers
    return BW / 2 if u[0] == "s" and (1, 1) in (u[2], v[2]) else BW
def routes(g, a, b):
    """all shortest routes as lists of (from, to, ns)"""
    d = {a: 0.}; q = [(0., a)]
    while q:
        x, u = heapq.heappop(q)
        if x > d[u] + 1e-9: continue
        for v, ns, _ in g[u]:
            if x + ns < d.get(v, 1e9) - 1e-9: d[v] = x + ns; heapq.heappush(q, (x + ns, v))
    def back(v): return [[]] if v == a else [r + [(u, v, ns)] for u, ns, _ in g[v] if u in d and abs(d[u] + ns - d[v]) < 1e-9 for r in back(u)]
    return d[b], back(b)

class Net:
    def __init__(s, sram=True, centre=0.):
        g = graph("8", sram); s.pairs = [(a, b) for a in CORES for b in CORES if a != b]
        s.r = {p: routes(g, ("c", p[0]), ("c", p[1])) for p in s.pairs}
        s.unit, s.base = {}, {}                                       # link load per 1 TB/s sent by each core, and the steady load
        for p in s.pairs: s.add(s.unit, s.r[p][1], 1 / 7)
        s.feed = {}
        if centre:
            for c in CORES:                                           # the middle HBM feeds all eight cores evenly, by the nearest tile
                opt = [routes(g, m, ("c", c)) for m in CENTRE]; lo = min(o[0] for o in opt)
                s.feed[c] = [r for o in opt if o[0] < lo + 1e-9 for r in o[1]]; s.add(s.base, s.feed[c], centre / 8)
    def add(s, load, rs, x):
        for r in rs:
            for u, v, _ in r:
                if cap(u, v): load[u, v] = load.get((u, v), 0.) + x / len(rs)
    def full(s): return min((cap(*k) - s.base.get(k, 0.)) / x for k, x in s.unit.items())      # TB/s sent by each core when the first link fills
    def busiest_base(s): return max(x / cap(*k) for k, x in s.base.items())
    def wait(s, k, load):                                             # M/D/1 queue, ns
        rho = (s.unit.get(k, 0.) * load + s.base.get(k, 0.)) / cap(*k); return rho / (2 * (1 - rho)) * PKT / cap(*k) / 1e3 if rho < 1 else float("inf")
    def delay(s, load):
        """average over pairs, ns: noc.py's delay plus queues"""
        return sum(ns + sum(s.wait((u, v), load) for r in rs for u, v, _ in r if cap(u, v)) / len(rs) for ns, rs in s.r.values()) / len(s.r)
    def simulate(s, load, n=150000, seed=1):
        """the same by sending packets one by one; first tenth discarded"""
        rnd = random.Random(seed); ev, t, k = [], 0., itertools.count()
        feed = sum(1 for _ in s.feed) and sum(s.base.values()) and HBM_MID; rate = (8 * load + feed) * 1e3 / PKT      # packets per ns
        for i in range(n):
            t += rnd.expovariate(rate); own = rnd.random() < 8 * load / (8 * load + feed)
            r = rnd.choice(s.r[rnd.choice(s.pairs)][1] if own else s.feed[rnd.choice(CORES)]); heapq.heappush(ev, (t, next(k), r, 0, t, own and i > n / 10))
        free, tot, cnt = {}, 0., 0
        while ev:
            t, _, r, i, t0, keep = heapq.heappop(ev)
            if i == len(r):
                if keep: tot += t - t0; cnt += 1
                continue
            u, v, ns = r[i]; c = cap(u, v)
            if c: go = max(t, free.get((u, v), 0.)); free[u, v] = go + PKT / c / 1e3; t = go
            heapq.heappush(ev, (t + ns, next(k), r, i + 1, t0, keep))
        return tot / cnt

if __name__ == "__main__":
    print(f"{BW} TB/s per cell boundary and direction, {PKT:.0f}-byte packets")
    for name, net in (("ring only", Net(False)), ("ring + SRAM tier", Net()), ("ring + SRAM tier, middle HBM busy", Net(centre=HBM_MID))):
        f = net.full(); print(f"{name}: first link full when each core sends {f:.2f} TB/s" + (f" (middle HBM alone fills {net.busiest_base():.0%} of a link)" if net.base else ""))
        print("   " + "; ".join(f"{x:.0%} of that: {net.delay(x*f):.2f} ns (packets {net.simulate(x*f):.2f})" for x in (.01, .5, .8, .95)))
    steps, users = 160, 64                                             # two sums per layer, 80 layers
    b = steps * users * 8192 * 2; print(f"summing partial results, {users} users, 16-bit: {b/1e6:.0f} MB per core and step; at 121 steps/s {b*121/1e9:.0f} GB/s")
