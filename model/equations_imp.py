"""Equations of the improvement text as PNG files, same look as the published ones. Run: python3 equations_imp.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import equations as e
e.OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "images", "eq")
EQ = {
 "imp-01-pressure": [r"\Delta p=\dfrac{2\,(f\,Re)\,\mu\,v\,L}{D_h^{\,2}}+K\,\dfrac{\rho\,v^2}{2}"],
 "imp-02-film": [r"h=\dfrac{Nu(x^*)\,k_w}{D_h},\qquad x^*=\dfrac{x}{D_h\,Re\,Pr}"],
 "imp-03-fin": [r"\eta=\dfrac{\tanh(mH)}{mH},\qquad m=\sqrt{\dfrac{2h}{k_s\,t}}", r"h_{plate}=h\,\dfrac{c+2\,\eta\,H}{c+t}"],
 "imp-04-warming": [r"\rho\,c_p\,Q\,\dfrac{dT_w}{dx}=q^{\prime}(x)"],
 "imp-05-limit": [r"P_{HBM}=\dfrac{85-T_{in}-\theta_0}{r_{HBM}}"],
 "imp-06-cooling-power": [r"P_{all}=P_{chip}+\dfrac{\Delta p\,Q}{0.63}+P_{cooling}", r"COP=4.5\,[\,1+0.03\,(T-10)\,]"],
}
os.makedirs(e.OUT, exist_ok=True)
for n, l in EQ.items(): e.draw(n, l); print(n)
