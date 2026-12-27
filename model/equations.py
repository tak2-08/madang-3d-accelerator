"""Draws the equations of the long posts as PNG files, because some GitHub apps show math markup as raw code.

Run:  python3 equations.py        (needs matplotlib)
"""
import os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"mathtext.fontset": "cm", "font.family": "serif"})
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "images", "eq")
W = 1200                                    # px; every image has the same width, so the letters have one size
EQ = {
    "01-heat-equation": [r"\dfrac{\partial}{\partial x}\left(k_{xy}\,\dfrac{\partial T}{\partial x}\right)+\dfrac{\partial}{\partial y}\left(k_{xy}\,\dfrac{\partial T}{\partial y}\right)",
                         r"+\;\dfrac{\partial}{\partial z}\left(k_{z}\,\dfrac{\partial T}{\partial z}\right)+q=0"],
    "02-heat-flow": [r"Q_{ab}=G_{ab}\,(T_a-T_b)"],
    "03-conductance": [r"G_{side}=\dfrac{2\,k_a k_b}{k_a+k_b}\;t", r"G_{up}=\dfrac{s^2}{\dfrac{t_a}{2k_a}+\dfrac{t_b}{2k_b}}"],
    "04-water": [r"q^{\prime\prime}=h\,(T_s-T_w)", r"G_w=\dfrac{s^2}{\dfrac{1}{h}+\dfrac{t}{2k}}"],
    "05-system": [r"\sum_{b}\,G_{ab}(T_a-T_b)+G_w(T_a-T_w)=Q_a", r"A\,\theta=Q,\qquad \theta=T-T_w"],
    "06-voltage": [r"\dfrac{1}{R_s}\left(\dfrac{\partial^2 V}{\partial x^2}+\dfrac{\partial^2 V}{\partial y^2}\right)+J=0", r"R_s=\dfrac{\rho}{d}"],
    "07-voltage-example": [r"2\times\dfrac{R_s\,I}{2}=2\times\dfrac{0.00086\times 80}{2}\approx 0.069\ \mathrm{V}"],
}

def draw(name, lines):
    row = [250 if "s^2}" in l else 180 if "frac" in l or "sum" in l else 110 for l in lines]
    H = sum(row) + 50
    fig = plt.figure(figsize=(W / 200, H / 200), dpi=200, facecolor="#f6f8fa"); y = H - 25
    for l, r in zip(lines, row):
        t = fig.text(.5, (y - r / 2) / H, f"${l}$", ha="center", va="center", fontsize=21, color="#1c242e"); y -= r
        b = t.get_window_extent(fig.canvas.get_renderer())
        assert b.x0 > 20 and b.x1 < W - 20, (name, b)
    fig.savefig(os.path.join(OUT, name + ".png"), dpi=200, facecolor=fig.get_facecolor(), metadata={"Software": None}); plt.close(fig)

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for n, l in EQ.items(): draw(n, l); print(n)
