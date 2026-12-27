"""Voltage lost on the way in: columns, solder joints, shelf and tier, at the 6 V stage.

DC only. Contact resistance beyond the solder itself, vias and the last step down at the cores are left out.
Run:  python3 columns.py        (needs numpy, scipy)
"""
import power
VOLT = 6.; LOAD = 480 + 45 + 58.                     # W at 6 V: cores, SRAM and the loss of the converters under the cores
N_COL = 52; COL, TALL = 1.2e-3, 0.85e-3              # columns in all; side and height, from the HBM to the SRAM tier [a]
JOINT, RHO_S = 50e-6, 13.2e-8                        # solder thickness [a]; SAC305 resistivity [s]
OVER = 1.1e-3 + 0.5e-3                               # m from the middle of a column to the edge of the nearest core: 0.6 + 0.5 mm shelf, 0.5 mm gap [a]

def path(sides):
    n = N_COL // (4 // sides); amp = LOAD / VOLT; each = amp / (n / 2)         # half the columns bring current in, half take it back
    r_col = power.RHO * TALL / COL ** 2; r_sol = 2 * JOINT * RHO_S / COL ** 2     # one joint at each end
    col = 2 * each * (r_col + r_sol)
    shelf = 2 * power.RS * (amp / sides) * OVER / 36e-3
    tier = power.drop(VOLT, False, p_core=LOAD / 8, sides=sides)
    return dict(n=n, amp=amp, each=each, density=each / (COL * 1e3) ** 2, r_col=r_col, r_sol=r_sol, col=col, shelf=shelf, tier=tier, total=col + shelf + tier)

if __name__ == "__main__":
    print(f"{LOAD:.0f} W is {LOAD/48:.0f} A at 48 V and {LOAD/VOLT:.0f} A at {VOLT:.0f} V")
    for sides in (4, 2):
        p = path(sides)
        print(f"{sides} sides, {p['n']} columns: {p['each']:.1f} A each ({p['density']:.1f} A/mm2); column {p['r_col']*1e6:.1f} + solder {p['r_sol']*1e6:.1f} uohm; "
              f"columns {p['col']*1e3:.2f} mV, shelf {p['shelf']*1e3:.1f} mV, tier {p['tier']*1e3:.1f} mV, total {p['total']*1e3:.1f} mV ({p['total']/VOLT:.2%})")
