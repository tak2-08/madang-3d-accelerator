# Model

Everything in the posts was computed or drawn from these files.

| File | What it does |
|---|---|
| `thermal.py` | Steady-state 3D heat-conduction model of the stack. `--json` rewrites `thermal_results.json` |
| `sensitivity.py` | Repeats the main cases with changed assumptions. Output: `sensitivity.txt` |
| `power.py` | DC voltage-drop model for the side feed, donut against full 3×3, and four fed edges against two |
| `noc.py` | Delay and energy between cores, round the ring and through the SRAM layer |
| `layout22.py` | Die yield, assembly yield and size of the layout with two long and two small dies |
| `variants.py` | Thermal cases for the 2+2 layout, the edge rim, the HBM generations and the thin custom memory. Output: `variants_results.json` |
| `product.py` | Size, cost, performance and the comparison table (paper estimates) |
| `build_model.py` | Builds the 3D geometry and renders all nine images and the two STL files. `--draft` is faster |
| `equations.py` | Draws the equations of the long posts (`images/eq/`) |

Needs Python 3 with `numpy`, `scipy`, `pillow`, `numba` and, for the equations, `matplotlib`.

These are simple models for comparing layouts. They do not include water flow, detailed power maps, contact and column resistance, or mechanical stress. The drawings and STL files exaggerate thickness and are not to scale.
