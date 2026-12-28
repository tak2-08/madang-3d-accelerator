"""The numbers in the posts must match what the code gives, in all four languages.

Run from the top folder:  python3 -m pytest -q
"""
import json, os, re, sys
import pytest
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path.insert(0, os.path.join(ROOT, "model"))
import columns, congestion, noc, product, thermal, variants, water
LANGS = ("en", "ko", "zh", "ja")
def text(kind, lang):
    name = {"readme": "README.md" if lang == "en" else f"README.{lang}.md"}.get(kind, f"docs/madang-{kind}.{lang}.md")
    return open(os.path.join(ROOT, name), encoding="utf-8").read()
def shown(kind, *values):
    """each value stands in the text of every language as a whole number, not as part of a longer one; spaces before units are ignored"""
    for lang in LANGS:
        t = re.sub(r"(?<=\d) (?=[A-Za-zµ°%])", "", text(kind, lang))
        for v in values: assert re.search(r"(?<![\d.,])" + re.escape(v) + r"(?![\d]|[.,]\d)", t), f"{v} is not in the {kind} text ({lang})"

def test_base_temperature():
    r = thermal.solve(**thermal.CASES[next(k for k in thermal.CASES if k.startswith("W2"))])
    shown("long", f"{r['hbm_max']:.1f}°C"); shown("readme", f"{r['hbm_max']:.1f}°C")

def test_stored_temperatures():
    r = json.load(open(os.path.join(ROOT, "model", "thermal_results.json"))); case = lambda k: next(v for n, v in r.items() if n.split()[0] == k)
    shown("long", *(f"{case(k)['hbm_max']:.1f}°C" for k in ("W0", "W2", "S1")))

def test_delay():
    for sram in (False, True):
        for kind in ("readme", "appendix"): shown(kind, f"{congestion.Net(sram).delay(1e-6):.1f}ns")

def test_congestion():
    ring, both, busy = congestion.Net(False), congestion.Net(True), congestion.Net(True, congestion.HBM_MID)
    shown("appendix", *(f"{n.full():.2f}TB/s" for n in (ring, both, busy)))
    shown("appendix", *(f"{n.delay(x * n.full()):.1f}ns" for n in (ring, both) for x in (.5, .8, .95)), f"{busy.busiest_base():.0%}")
    assert both.simulate(.8 * both.full(), 40000) == pytest.approx(both.delay(.8 * both.full()), rel=.06)

def test_cost():
    kinds = [dict(), dict(two=True), dict(two=True, salvage=True)]
    shown("appendix", *(f"{product.cost(c, **k)['total']:,.0f}" for k in kinds for c in product.CASES.values()))
    shown("appendix", *(f"{product.dies_per_wafer(a):.0f}" for a in (product.CORE, product.LONG, product.TILE)))
    shown("appendix", str(product.count_on_wafer(11, 11)), str(product.count_on_wafer(32.8, 11)), str(product.count_on_wafer(product.STACK[0] / 2, product.STACK[1] / 2)))

def test_performance():
    gb, bw, pf, w, _ = product.OURS
    shown("appendix", f"{bw:.1f}", f"{pf:.1f}", f"{w:,.0f}", f"{product.step(bw, pf, 1)[2]:.0f}", f"{product.step(bw, pf, 64)[2]:,.0f}")
    shown("readme", f"{bw:.1f}TB/s", f"{pf:.1f}PFLOPS", f"{w:,.0f}W")

def test_water():
    for zones in (1, 3, 6, 12):
        p = water.plate(zones); shown("appendix", f"{p['v']:.1f}m/s", f"{p['kpa']:,.0f}kPa")
    for w, h, f in ((1, 1, 14.23), (1, 2, 15.55)): assert water.duct(w, h)[0] == pytest.approx(f, rel=.01)      # textbook values
    shown("appendix", *(f"{water.warming(q):.1f}°C" for q in (705., water.HEAT)))

def test_columns():
    for sides in (4, 2):
        p = columns.path(sides)
        shown("appendix", f"{p['each']:.1f}A", f"{p['total'] * 1e3:.1f}mV", f"{p['total'] / columns.VOLT:.2%}"); shown("long", f"{p['each']:.1f}A", f"{p['total'] / columns.VOLT:.2%}")

def test_improved():
    rows = json.load(open(os.path.join(ROOT, "model", "classes.json")))
    at = lambda d, cls: next(r for r in rows if r["d"] == d and r["cls"] == cls and r["q"] == 5.)
    for cls in ("W17", "W27", "W32", "W40", "W45"):
        b, n = at("base", cls), at("new", cls)
        shown("improved", f"{b['w']:.1f}W", f"{b['sum']:.1f}TB/s", f"{b['tok']:,.0f}", f"{b['chip']:,.0f}W", f"{b['cool']:.0f}W", f"{b['eff']:.1f}")
        shown("improved", f"{n['sum']:.1f}TB/s", f"{n['tok']:,.0f}", f"{n['chip']:,.0f}W", f"{n['hbm']:.1f}°C", f"{n['cool']:.0f}W", f"{n['eff']:.1f}")
    gb, bw, pf, w, _ = product.OURS; now = [f"{bw:.1f}TB/s", f"{product.step(bw, pf, 64)[2]:,.0f}", f"{w:,.0f}W"]
    full = f"{product.step(36., pf, 64)[2]:,.0f}"; assert full == f"{at('new', 'W32')['tok']:,.0f}"
    shown("improved", *now, full, f"{product.step(36., pf, 1)[2]:.0f}"); shown("readme", *now, full, f"{at('new', 'W32')['sum']:.1f}TB/s")

def test_languages_have_the_same_shape():
    for kind in ("readme", "long", "appendix", "improved"):
        shape = {tuple(len(re.findall(p, text(kind, l), re.M)) for p in (r"^\|", r"^#+ ", r"^!\[", r"^- ", "†")) for l in LANGS}
        assert len(shape) == 1, (kind, shape)
