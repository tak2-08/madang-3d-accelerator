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
| `water.py` | Pressure, pumping power and warming of the water in the microchannels |
| `columns.py` | Voltage lost in the power columns, solder joints, shelf and tier at 6 V |
| `congestion.py` | Queueing delay between cores and the traffic at which the first link fills up |
| `build_model.py` | Builds the 3D geometry and renders all nine images and the two STL files. `--draft` is faster |
| `build_video.py` | Renders the 30-second tour on the front page from the same geometry. Needs ffmpeg, takes about an hour. `--quick` makes a small one |
| `equations.py` | Draws the equations of the long posts (`images/eq/`) |

Needs Python 3 with `numpy`, `scipy`, `pillow`, `numba` and, for the equations, `matplotlib`. [`requirements.txt`](../requirements.txt) lists the versions we used. `python3 -m pytest -q` in the top folder checks that the main numbers in the posts still match the code, in all four languages.

These are simple models for comparing layouts. The thermal model does not include water flow, detailed power maps or contact resistance; water flow, column resistance and network queues are estimated separately. Mechanical stress is not covered. The drawings and STL files exaggerate thickness and are not to scale.
