# MADANG improved: flip the HBM and cool it from below too

[Short version](../README.md) | [Long version](madang-long.en.md) | **English** | [中文](madang-improved.zh.md) | [한국어](madang-improved.ko.md) | [日本語](madang-improved.ja.md)

> A proposal to reduce the weaknesses of the [base structure](madang-long.en.md). The base structure stays as it is, and this stands beside it.

<sub>Basic idea: [tak2](https://github.com/tak2-08) (19, no formal training in this field) · Improvements, calculations, drawings and text: Claude · † tak2's idea</sub>

The biggest weakness of the original is that the HBM gets hot first. The improved version changes two things.

1. **Flip the HBM.** The base die, where signals and power enter, moves to the top and bonds directly to the SRAM tier.
2. **Add a second water plate on the freed underside.** The DRAM's heat leaves downwards and the cores' heat upwards.

The ring of eight small cores<sup>†</sup>, the T-shaped cooling block with its top plate and centre in one piece<sup>†</sup>, the SRAM tier between the cores and the HBM<sup>†</sup> and the power coming in from the sides<sup>†</sup> all stay.

**On paper, the HBM runs at full speed, and with 64 users at once the tokens per second rise from 7,691 to 14,203.** Both structures were calculated the same way, with 40°C water entering the chip. These are paper estimates, not results from a real chip or a detailed simulation.

<picture>
  <source type="image/avif" srcset="../images/madang-improved-tour.avif">
  <img alt="30-second animated tour of the improved version: assembled view, layers coming apart with the flipped HBM and the lower water plate, a section with heat leaving both ways, and the two versions side by side" src="../images/madang-improved-tour.webp">
</picture>

<sub>30-second tour of the improved version. Not to scale. [Download the sharper video (MP4, 4 MB)](https://github.com/tak2-08/madang-3d-accelerator/raw/main/images/madang-improved-tour.mp4)</sub>

![Sections of the original and the improved version](../images/imp-04-before-after.png)

A is the original and B the improved version. Red arrows are the cores' heat, blue arrows heat that goes straight to the water, yellow lines power, and green arrows data. The drawing is not to scale.

## 1. The weaknesses to fix

| Weakness | State of the original |
|---|---|
| HBM temperature | Reaches the 85°C limit first and runs at about 54% of full speed |
| Water temperature | Taken as a single 40°C, with the loss from warming put at about 8% by a cautious rule |
| Water distribution layer | Described as necessary but missing from the drawings |
| Power | Needs an SRAM shelf for the side columns, and 58 W of converter heat appears under the cores |
| Congestion | All data of the centre HBM has to leave sideways |
| Cost and yield | A large SRAM tier and 21 bonded parts |
| Earlier patents | IBM US 7,928,562 and Google US 11,158,566 cover similar structures |

## 2. The candidates and why we chose this one

A simple model did the first screening, with 40°C water and a 2 mm copper plate. This stage came before the detailed model of the later sections. HBM4E at full speed draws 65.5 W per stack.

| Candidate | Power per HBM stack at 85°C | Verdict |
|---|---|---|
| Original | 35.6 W | Reference |
| Cooling block also reaches down over the outer rim | 45.6 W | Helps, but not enough |
| Metal contact layer | 42.7 W | Helps, but not enough |
| Rim + metal contact layer | 56.7 W | **First-step alternative.** The best of the options that keep the overall structure |
| Voltage converters moved under the centre post | 36.8 W | Dropped: almost no gain |
| 0.5 mm cooling walls between the cores | 35.9 W | Dropped: no gain, and it cuts the direct links between cores |
| HBM on top of the cores, cooled from above only | Impossible | Dropped: 112.7°C even at 20 W per stack |
| HBM on top of the cores, cooled above and below | Full speed | Dropped: it cools well, but the T-shaped block and the centre cooling disappear |
| **Flipped HBM with a water plate below** | **Full speed** | **Chosen** |

Placing the HBM beside the cores would probably make the heat easier. But that would abandon the idea itself, so we did not calculate it.

**There is a reason why flipping is the key.** Cooling the underside with water was tak2's question, asked together with how power would then get in, and it appears as an extension in [section 7.2 of the long version](madang-long.en.md). What is new here is flipping the HBM. In the original, the HBM's power and signals enter from the underside, which leaves no room for a water plate. With the HBM flipped, nothing electrical has to pass through the underside, and the two no longer collide.

## 3. Structure

![Assembled](../images/imp-01-assembled.png)

![Exploded view](../images/imp-02-exploded.png)

![Section](../images/imp-03-section.png)

| No. | Part |
|---|---|
| 1 | T-shaped cooling block: fine channels and centre post in one piece |
| 2 | Eight cores |
| 3 | SRAM tier |
| 4 | Where the centre post makes contact |
| 5, 19 | Nine HBM stacks and their base dies (now on top) |
| 6, 7 | Power columns, power bars |
| 8 | Bottom substrate of the original (drawing A only) |
| 9 | Water inlets and outlets |
| 15 | Package frame with an open centre |
| 16 | Lower water plate |
| 17 | Water distribution layer: cold (blue) and warm (red) ducts alternate |
| 18 | Signal columns to the outside |

**Power for both the cores and the HBM comes in from the sides.** It rises through columns on two edges and splits at the SRAM tier, up to the cores and down to the HBM. Outside signals use the other two edges. All four edges need a shelf, so the SRAM tier grows from 39.5×39 mm to 43.5×39 mm.

**HBM data goes straight up into the SRAM tier above it.** The centre HBM becomes about twice as fast, so we also widened the links from the SRAM tier to the centre from 2 TB/s to 4 TB/s.

## 4. Dimensions and fabrication of the cooling block

![Detail of the water channels](../images/imp-06-cooler-detail.en.png)

Both structures use the same cooling block design, so that only the difference in layout is compared.

| Item | Value | Basis |
|---|---|---|
| Material and process | Silicon, deep-etched, with a fusion-bonded lid | Sources [1][2] |
| Channel width, wall, depth | 50 µm, 50 µm, 300 µm (six times as deep as wide) | Almost the same as the 1981 experiment [1] |
| Thickness under the channels | 0.2 mm | Assumption |
| Cooled area | 40×36 mm | Assumption |
| Centre post | A step of about 0.21 mm made by etching. The channel floor stays flat | Assumption |
| Water distribution layer | 5 zones, ducts 3.6 mm wide and 3 mm high | Assumption. Dividing into zones follows source [2] |
| Distance the water travels in a fine channel | 4 mm | Follows from the number of zones |
| Flow rate | 5 L/min in total. Improved version: 3 L above, 2 L below | Assumption. Same total as before |
| Cores | 11×11 mm, 0.15 mm thick, 480 W for eight | Same as the original |
| SRAM tier | 0.1 mm thick, 45 W plus 58 W from the converters | Same as the original |
| HBM | 12.8×11 mm sites, 0.72 mm thick, vertical conductivity 7 W/mK | Thickness and conductivity are assumptions |
| Contact layer | 0.05 mm, 5 W/mK | Assumption |

We compared other fabrication methods under the same conditions. The values are the limit per stack in the original structure.

| Method | Channels | Limit | Verdict |
|---|---|---|---|
| Thin copper fins shaved from a block | 100/100 µm, 1 mm deep | 34.7 W | The most common method |
| Same method, state of the art | 50/50 µm, 1 mm deep | 37.2 W | The best, but still hard to mass-produce at this size |
| Electrochemical 3D printing of copper [3] | 66/66 µm, 0.4 mm deep | 36.2 W | Promising |
| Silicon etching | 80/40 µm, 0.4 mm deep | 33.8 W | |
| **Silicon etching** | **50/50 µm, 0.3 mm deep** | **35.4 W** | **Chosen** |

We chose silicon for three reasons. The size was confirmed by experiment long ago, it expands with heat like the chips below it, and the centre step can be etched together with the rest. The method changes the result by less than 10%. **Changing the structure matters far more.**

**The distribution layer is essential.** Without it, sending the water 40 mm from one end to the other would lose about 2,440 kPa of pressure, and the pump would have to put 204 W into the water. With the layer, it is 25 kPa and 2 W.

## 5. How it was calculated

One calculation runs from the water channels all the way to the HBM speed. The code is [`cooling.py`](../model/cooling.py) and [`classes.py`](../model/classes.py).

**Pressure loss.** Friction in a rectangular duct plus entry and exit losses. <i>D<sub>h</sub></i> is the effective diameter of the channel and *v* the flow speed. This also gives how evenly the water splits between zones.

![Pressure loss equation](../images/eq/imp-01-pressure.png)

**How well the water takes up heat.** Heat transfers better near the channel inlet. We did not guess that effect (*Nu*) but solved the channel cross-section directly.

![Heat transfer equation](../images/eq/imp-02-film.png)

**Efficiency of the walls.** A wall gets less warm towards its top, so its area counts for less. *c* is the channel width, *t* the wall thickness and *H* the depth.

![Wall efficiency equation](../images/eq/imp-03-fin.png)

**Warming of the water.** The water temperature rises along the channel with the heat taken up. It is solved together with the temperature map of the chip.

![Water temperature equation](../images/eq/imp-04-warming.png)

**HBM limit.** <i>θ<sub>0</sub></i> is the temperature rise caused by the other parts, and <i>r<sub>HBM</sub></i> the rise per watt in each stack. Power converts to speed as in the earlier texts.

![HBM limit equation](../images/eq/imp-05-limit.png)

At 40°C and 5 L/min, the Reynolds number in the upper channels is about 200 in the original and 120 in the improved version, so the flow is laminar. Referred to the plate area, the heat transfer coefficient is about 220,000 and 207,000 W/m²K.

## 6. Water temperature by ASHRAE class

Using the ASHRAE classes instead of a single 40°C was tak2's suggestion. A W class is an upper limit for the **facility water** that the building supplies [4]. The water entering the chip has passed a heat exchanger and is warmer. We add 5°C here [5]; in practice it ranges from 3°C to more than 15°C. There are also S classes that refer directly to the water on the chip side, listed below. The formal document for the S classes is sold for a fee, so we checked them only in explanatory material.

![Speed and efficiency by class](../images/imp-05-classes.en.png)

**Original** (5 L/min)

| Class | Water entering the chip | Per HBM stack | HBM total | Tokens per second (64 users) | Chip power | Cooling power | Tokens/s per watt |
|---|---|---|---|---|---|---|---|
| W17 | 22°C | 53.9 W | 29.7 TB/s | 11,706 | 1,168 W | 242 W | 8.3 |
| W27 | 32°C | 43.6 W | 24.0 TB/s | 9,477 | 1,076 W | 183 W | 7.5 |
| W32 | 37°C | 38.5 W | 21.2 TB/s | 8,361 | 1,029 W | 21 W | 7.9 |
| W40 | 45°C | 30.3 W | 16.7 TB/s | 6,573 | 955 W | 19 W | 6.7 |
| W45 | 50°C | 25.1 W | 13.8 TB/s | 5,455 | 909 W | 41 W | 5.7 |

**Improved version** (5 L/min; in every class the HBM runs at 65.5 W, 36.0 TB/s, 14,203 tokens per second and 1,338 W of chip power)

| Class | Water entering the chip | HBM peak temperature | Cooling power | Tokens/s per watt |
|---|---|---|---|---|
| W17 | 22°C | 48.3°C | 277 W | 8.8 |
| W27 | 32°C | 58.3°C | 228 W | 9.1 |
| W32 | 37°C | 63.3°C | 27 W | 10.4 |
| W40 | 45°C | 71.3°C | 27 W | 10.4 |
| W45 | 50°C | 76.3°C | 60 W | 10.2 |

We assumed a chiller and a cooling tower for W17 and W27, a cooling tower for W32 and W40, and a dry cooler for W45. The tokens per watt include the chip, the pump and the cooling power.

![Cooling power equation](../images/eq/imp-06-cooling-power.png)

0.63 is the efficiency of the pump and motor. COP is the heat a chiller moves per watt of electricity, and *T* is the temperature of the water it makes. The reference value of 4.5 and the 3% per 1°C come from public material [6][7]. A cooling tower is taken to use 2% of the heat it moves as electricity, and a dry cooler 4.5% [6].

If the chip-side water is set directly by S class, the HBM totals of the original in TB/s are as follows. The improved version gives 36.0 TB/s from S20 to S50.

| S20 | S25 | S30 | S35 | S40 | S45 | S50 |
|---|---|---|---|---|---|---|
| 30.8 | 28.0 | 25.2 | 22.3 | 19.5 | 16.7 | 13.8 |

### 6.1 Colder, and more of it

**In the original, each 1°C of colder water adds about 0.57 TB/s to the HBM total.** That is about 2.9% of the value at 40°C. Full speed would need water at about 11°C. But the water entering the chip has to stay at least 2°C above the room's dew point, or droplets form. With a dew point of 15°C, the floor is about 17°C. So **the original cannot reach full speed with colder water alone.**

**The improved version keeps full speed with water up to about 58°C.** Colder water adds no speed, only temperature margin. From there on, what limits the speed is not heat but the HBM itself and, with very many users, the compute of the cores.

Pushing more water helps only a little. These values are for 40°C water entering the chip.

| Flow (total) | Limit of the original | Pressure loss | HBM temperature, improved | Pressure loss |
|---|---|---|---|---|
| 1 L/min | 29.3 W | 4 kPa | 76.4°C | 3 kPa |
| 2 L/min | 33.0 W | 9 kPa | 69.8°C | 5 kPa |
| 3 L/min | 34.3 W | 14 kPa | 67.9°C | 8 kPa |
| 5 L/min | 35.4 W | 25 kPa | 66.3°C | 14 kPa |
| 8 L/min | 36.1 W | 43 kPa | 65.4°C | 24 kPa |
| 12 L/min | 36.6 W | 70 kPa | 64.9°C | 38 kPa |

### 6.2 The best conditions

| | Fastest | Most efficient |
|---|---|---|
| **Original** | W17, 12 L/min: 30.5 TB/s, 12,025 tokens per second, 30 W pump | W17, 8 L/min: 11,897 tokens per second, 8.3 tokens/s per watt |
| **Improved** | The same in all five classes: 36.0 TB/s, 14,203 tokens per second | W32 or W40, 2 to 3 L/min: 10.4 tokens/s per watt |

For the original, cold water pays off even though the chiller uses extra electricity. Without a chiller, W32 is the better choice, at 7.9 tokens/s per watt, which is not far behind.

The improved version needs no chiller. On paper 1 L/min is the most efficient by a hair, but the HBM then rises to 81.4°C and the water leaves at 63°C, with no margin. That is why we recommend 2 to 3 L/min. **Allowing for the risk that our assumptions are wrong, W32 is the safe class.** Section 8 explains why.

### 6.3 What becomes of the earlier 8% loss

Earlier we assumed, to be cautious, that every HBM suffers the full warming of the water, and wrote that the speed falls from 2.19 to 2.02 TB/s per stack. Solved with real channels, it is **2.17 TB/s, a loss of about 1%.** Each zone gets fresh water, so there is no "last HBM that gets the warmest water". The water warms by up to about 4°C, depending on the place.

The differences between places are larger. If each stack runs up to its own limit instead of all at the same speed, the middle row of the original can use 45.7 to 59.3 W and the two outer rows about 35.4 W. The total then rises from 19.5 to about 22.2 TB/s. What really changes the result is not the warming but the **temperature of the incoming water**.

## 7. Before and after

Both structures went into the same model with 40°C water entering the chip and 5 L/min in total.

| Item | Original | Improved |
|---|---|---|
| HBM peak temperature | 85.0°C (the limit) | 66.3°C |
| Core peak temperature | 58.0°C | 57.6°C |
| SRAM peak temperature | 74.3°C | 65.3°C |
| Speed per HBM stack | 2.17 TB/s | **4.0 TB/s** |
| HBM total | 19.5 TB/s | **36.0 TB/s** |
| Tokens per second, 64 users | 7,691 | **14,203** |
| Tokens per second, 1 user | 191 | **354** |
| Compute | 6.6 PFLOPS | 6.6 PFLOPS |
| Chip power | 1,002 W | 1,338 W |
| Tokens/s per watt of chip power | 7.7 | **10.6** |
| Pressure loss | 25 kPa | 14 kPa |
| Current per side column | 7.5 A | 15.9 A |
| Supply voltage loss (6 V) | 0.43% | 0.89% |
| Limit per core under congestion | 2.27 TB/s | 2.33 TB/s |
| Area of the SRAM tier | 1,540 mm² | 1,697 mm² |
| Bonded parts | 21 | 22 |
| Estimated cost (low / middle / high) | $8,420 / 19,803 / 33,122 | $8,909 / 20,915 / 36,093 |

The middle cost estimate rises by about 6% and the tokens by about 85%. The HBM price is taken to be the same in both. If a flipped HBM costs more than the standard part, the gap grows. Raising the supply to 12 V cuts the voltage loss to 0.22%.

## 8. What is solved and what remains

| Weakness | Result |
|---|---|
| HBM temperature and speed | **Solved on paper.** About 19°C of margin even at full speed |
| Loss from water temperature | **Solved on paper.** Full speed in all five classes |
| Water distribution layer | **Solved.** Its dimensions are set and it is in the drawings |
| Congestion | **Slightly better.** This holds with the centre links doubled. Without that it gets worse, at 1.56 TB/s |
| Power | **Remains.** The voltage loss is small, but the current in the side columns doubles |
| Cost and yield | **Slightly worse.** One more part and one more bond |
| Earlier patents | **Unchanged.** The T-shaped block and the ring stay, so the similarities stay too |

**There are new weaknesses as well.**

- Water runs under the chip. A leak would endanger the board as well.
- The package and the board need an opening in the middle, and such a frame must not warp.
- The lower plate has to touch all nine HBM stacks even if their heights differ slightly.
- A flipped HBM is not a standard product. It needs the cooperation of an HBM maker.
- Channels 50 µm wide clog easily. The industry's coolant guideline calls for filtering to 50 µm and recommends 25 µm [8]; this design needs a filter finer than 25 µm.

**Stacking all the worst assumptions shrinks the margin.** If 40% of the HBM's heat comes from the base die, its vertical conductivity is 4 instead of 7 W/mK, and moving data takes another 60 W, the HBM reaches 80.8°C with 40°C water. In that case full speed cannot be held once the water entering the chip exceeds 44.2°C. W40 plus 5°C is 45°C, slightly over that line. That is why we take W32 as the safe condition.

The other common changes are harmless. With a coolant that does not freeze (25% propylene glycol), the HBM is at 66.8°C.

## 9. Checks

| What was checked | Result |
|---|---|
| Friction and heat transfer in a rectangular duct | Within 0.4% of textbook values |
| The 1981 microchannel experiment [1] | Thermal resistance 0.080 to 0.083 against 0.090°C/W measured. The calculation is about 10% optimistic |
| Pressure in the same experiment | 324 kPa with water properties at 23°C, 181 kPa at 60°C. The measured 214 kPa lies between them |
| Energy | All 1,238 W entering the improved version leaves in the water |
| A second, separately written calculation | Limit of the original 36.3 W against 35.4 W; temperature of the improved version 65.9°C against 66.3°C |
| Grid halved (0.25 mm) | Limit of the original 35.6 W against 35.4 W |
| HBM split into 12 layers | 35.5 W against 35.4 W |

**Adding it up by hand gives a similar picture.** In the original, the HBM's own heat raises its temperature above the 40°C water by 12.9°C inside the HBM, 6.3 in the bonds, 9.3 in the contact layer, 1.6 in the base of the cooling block, 2.8 at the water's surface and 1.3 from the warming of the water. The heat of the cores, the SRAM and the converters brings it to 85°C.

**Not included:** hot spots inside the cores, changes over time, thermal expansion and warping, clogged channels, leaks, uneven bonds, and real heat exchangers and weather. We also did not check electrically whether a flipped HBM can send its signals upwards.

## 10. Numbers corrected in the earlier texts

We corrected the numbers of the original to match this more detailed calculation. 40°C means the **water entering the chip**.

| Item | Before | Now |
|---|---|---|
| Limit per HBM stack | 35.8 W | 35.4 W |
| Speed per HBM stack | 2.19 TB/s | 2.17 TB/s |
| HBM total | 19.7 TB/s | 19.5 TB/s |
| Tokens per second, 64 users / 1 user | 7,776 / 194 | 7,691 / 191 |
| Chip power | 1,005 W | 1,002 W |
| Loss from the warming water | about 8% | about 1% |
| Cooling block | 2 mm copper, channels assumed | Silicon, with dimensions and distribution layer set |

If 40°C is W40 facility water from the building, about 45°C enters the chip. The HBM total is then 16.7 TB/s and the tokens per second 6,573, about 15% lower. The layout comparisons in sections B to D of the [appendix](madang-appendix.en.md) still use the earlier simple model. They compare like with like, so their conclusions do not change.

## 11. Similar earlier work

This is a list of similar cases, not a legal opinion.

| Earlier work | Similar | Different |
|---|---|---|
| Shindo Eng Lab (reported by The Elec in October 2026; patent application) | **Closest to the improved version.** HBM under a GPU, liquid cooling above and below, power fed into the middle board through metal posts | Core ring, T-shaped block reaching into the centre, SRAM tier |
| IBM, 2018 [9] | Cools both sides of a chip with a silicon cold plate and an interposer containing water channels | Memory stack and T-shaped block |
| Intel patent US 12,300,579 (filed 2021) [10] | Runs water through an interposer in the middle of a 3D stack to cool the chips on both sides | The water passes between the layers |
| imec, 2025 [11] | Lowers the peak from 141.7°C to 70.8°C in a stack with HBM on a GPU, with double-sided cooling among several methods | The HBM is on top |
| Intel patent application US 2025/0112106 | Puts a heat-spreading plate on the back of a stack | No water |
| Patent application US 2024/0315054 | A package with flipped DRAM | Not a cooling structure |

**Flipping and double-sided cooling both exist already as separate ideas.** We do not claim to be the first.

## Sources

1. D. B. Tuckerman, R. F. W. Pease (1981). [High-performance heat sinking for VLSI](https://www.typeset.io/papers/high-performance-heat-sinking-for-vlsi-402w76qydr)
2. IBM, Electronics Cooling (2007-11). [A practical implementation of silicon microchannel coolers](https://www.electronics-cooling.com/2007/11/a-practical-implementation-of-silicon-microchannel-coolers/)
3. Fabric8Labs, Hot Chips 2025. [Presentation](https://hc2025.hotchips.org/assets/program/conference/day2/62_Fabric8Labs_Matthews_final-v3.pdf)
4. ASHRAE TC 9.9 (2021). [Emergence and Expansion of Liquid Cooling in Mainstream Data Centers](https://www.ashrae.org/File%20Library/Technical%20Resources/Bookstore/Emergence-and-Expansion-of-Liquid-Cooling-in-Mainstream-Data-Centers_WP.pdf)
5. OCP. [Test method for coolant distribution units](https://www.opencompute.org/documents/ocp-wp-l-lcdu-test-methodology-performance-rating-r1-pdf/)
6. A 2026 data centre cooling study by the US national laboratory NREL, now NLR. Efficiency values for chillers, cooling towers, dry coolers and pumps
7. Data Center Dynamics. [Hot water, cold water](https://www.datacenterdynamics.com/en/analysis/hot-water-cold-water/)
8. OCP (2026-10). [PG25 Guidelines](https://www.opencompute.org/wp-content/uploads/2026/10/OCP-PG25-Guidelines-V1.0.0.pdf)
9. IBM Research. [Dual-side heat removal by silicon cold plate and interposer with embedded fluid channels](https://research.ibm.com/publications/dual-side-heat-removal-by-silicon-cold-plate-and-interposer-with-embedded-fluid-channels)
10. [US 12,300,579 B2](https://patents.google.com/patent/US12300579B2). We could not read its later part and claims
11. TechPowerUp (2025-12). [imec 3D HBM-on-GPU study](https://www.techpowerup.com/343828/imec-3d-hbm-on-gpu-stco-study-shows-major-thermal-improvements)

We read source 6, the Shindo Eng Lab article and the two patent applications, but could not confirm their links again, so only their names are given.

## Licence

Text, images and code: [CC BY-NC 4.0](../LICENSE).

Contact: [dsclub2023@gmail.com](mailto:dsclub2023@gmail.com)
