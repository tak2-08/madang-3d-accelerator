"""Do the conclusions survive when the assumptions move?  Run: python3 sensitivity.py  (about a minute)"""
import thermal as t
base = dict(H_TOP=t.H_TOP, H_WEAK=t.H_WEAK, P_CORE=t.P_CORE, P_HBM=t.P_HBM)
tests = [("base", {})] + [(f"{k}={v:g}", {k: v}) for k, vs in dict(
    H_TOP=(2e4, 3e5), H_WEAK=(10, 1000), P_CORE=(30, 100, 150), P_HBM=(15, 30)).items() for v in vs]
print(f"{'assumption':14s}{'S1 max':>8s}{'S2 max':>8s}{'S3 max':>8s}{'S5 max':>8s}{'S2 centre':>11s}{'S2 edge':>9s}  hottest HBM point / averages, C")
for name, ch in tests:
    for k, v in {**base, **ch}.items(): setattr(t, k, v)
    r = [t.solve(**kw) for kw in (dict(mode="none"), {}, dict(barrier=True), dict(h_bot=t.H_TOP))]
    m = [x["hbm_max"] for x in r]
    print(f"{name:14s}" + "".join(f"{x:8.1f}" for x in m) + f"{r[1]['hbm_centre']:11.1f}{r[1]['hbm_edge']:9.1f}")
    assert m[2] > m[1] and m[1] < m[0] and m[3] < m[1] and r[1]["hbm_centre"] < r[1]["hbm_edge"]
print("ordering held in every row")
