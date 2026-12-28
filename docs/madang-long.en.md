# MADANG: a 3D AI accelerator with an empty centre

[Short version](../README.md) | **English** | [中文](madang-long.zh.md) | [한국어](madang-long.ko.md) | [日本語](madang-long.ja.md)

> Place eight compute cores in a square ring and lower a one-piece water block through the empty centre. Stack SRAM under the cores, and HBM under the SRAM.

<sub>Idea, its reasons and part of the research: [tak2](https://github.com/tak2-08) (19, no formal training in this field) · Formulas, text, calculations, drawings and the rest of the research: Claude · † tak2's idea</sub>

**This is a concept proposal.** There is no real chip and no detailed simulation. The temperature and voltage figures come from a simple model with stated assumptions, and the [code](../model/) is included. The companies named here have no connection to this proposal.

**About the name.** In a traditional Korean house, the rooms surround a courtyard called a *madang*. The centre is useful because it is empty. This structure works the same way, so we call it MADANG.

![Assembled view](../images/01-assembled.png)

## 0. tak2's idea

> "Eight small cores are combined into one large, square, donut-shaped core. A cooling block sits in its centre, and another sits on top of the combined core. Power is supplied from the sides of the large core. Beneath the core, SRAM serves as a data passage while also protecting the HBM from the core's heat, and beneath the SRAM is the HBM."<sup>†</sup>

**Korean original:**

> "8개 작은 코어 합친 큰 네모 도넛형 코어가 있고, 그 중앙에는 쿨링 블록이, 합친 큰 코어 상단에도 쿨링 블록이, 큰 코어 사이드로는 전력 공급이, 코어 하단에는 sram이 데이터 통로 역할을 해주면서 동시에 hbm을 코어 열기로 보호하며, sram 아래에는 hbm이."

The full [first proposal](original-proposal.en.md) is also here in translation.

This idea is the starting point. The rest of this post checks it against prior work and calculations and refines it. The changes are listed in [section 10](#10-what-we-refined).

## 1. Summary

- **Structure:** from top to bottom, a T-shaped water block, 8 cores, an SRAM tier and 9 HBM stacks.
- **Separate paths:** heat leaves through the top and centre, core power enters from the sides, and HBM power and signals use the bottom.
- **What it gains:** heat can leave through the centre without passing through a core, and side-fed power has less distance to travel.
- **What it does not gain:** at equal total power, its peak temperature is no lower than that of a full 3×3 layout.
- **Rough size, cost and performance** are in [section 13](#13-rough-size-cost-and-performance), and the detailed calculations are in the [appendix](madang-appendix.en.md).

## 2. Why a donut shape

A 3×3 grid has nine cells. MADANG puts cores in eight and gives the centre one to cooling, for three reasons.

1. **Every core touches an outer edge.** When power comes from the sides, the centre core is the farthest away, and this layout has no centre core. In a model feeding 0.75 V directly from four edges, the voltage drop was 93 mV for a full 3×3 and 59 mV for the donut. Part of that gap comes from having one core fewer. At equal total power it is 83 mV against 59 mV, so the layout alone cuts the drop by about 29%.
2. **Heat from the lower layers has another way out.** Under a full grid of cores, heat from the SRAM and HBM has to pass through hot cores. An empty centre opens one path that avoids them.
3. **The water block has room to reach down.** A cooler that would otherwise cover only the top can touch the SRAM tier directly at the centre.

**There are costs.** One compute cell is given up. Cores on opposite sides are farther apart: the average trip grows from 2.0 to 2.29 cells, and signals can cut straight across the hole only through the SRAM tier. With that route the average is 2.14. Small chiplets do improve yield, but they do so with or without a donut.

## 3. Why SRAM between the cores and the HBM

The original idea<sup>†</sup> gave two reasons.

**A data passage.** This reason still holds. The SRAM prefetches weights from the HBM, serves as a cache shared by the cores, and bridges core-to-core signals across the hole. Refining the design gave it one more job: its edge extends slightly past the cores and becomes the ledge that receives side power.

**Protecting the HBM from heat.** This reason had to be corrected. The SRAM tier is silicon, which spreads heat well rather than blocking it. The HBM also makes its own heat, and that heat has to leave upward. When we put an insulating layer between SRAM and HBM, the HBM peak rose from 76°C to 119°C.

So the SRAM is not a shield but a **buffer**. If half of each core's power is concentrated in a 3×3 mm spot, the HBM peak is about 2°C lower with the SRAM tier than without it (75.8°C against 77.6°C). That helps, but not by much. The main reason to put SRAM in the middle is data, not heat.

### How much core-to-core delay it removes

![Two routes between cores: A goes round the ring, B crosses under the post in the SRAM tier](../images/07-core-routes.png)

With the centre empty, cores on opposite sides must go round the ring (A), changing dies at every step. A network in the SRAM tier lets them cut across under the post (B)<sup>†</sup>. There are still eight cores. The ninth position is for cooling.

| 8 small dies | Average delay | Opposite edges | Average energy |
|---|---|---|---|
| Ring only | 9.6 ns | 16.8 ns | 3.3 pJ/bit |
| **With the SRAM-tier route** | **6.1 ns** | **7.2 ns** | **2.8 pJ/bit** |

These figures assume no congestion. There is a second effect. If one core reads data from the HBM and leaves it in the SRAM, the other seven need not go to the HBM at all. This helps when the same weights go to every core and when results are summed across cores. When eight cores use the same data, energy falls by about 44%.

**It reduces the delay but does not remove it.** Passing a signal to a neighbouring core through the SRAM-tier wiring takes 3.0 ns, less than the 4.2 ns of a direct link. Storing data in the SRAM and reading it back, however, takes 10.2 ns. Direct links are not needed for speed, but we would keep them to share the traffic and as a spare path. Traffic adds waiting time: in a simple queueing calculation, the average rises from 6.1 to 6.7 ns when the busiest link is 80% full. Details are in [appendix A and J](madang-appendix.en.md).

## 4. Structure

![Cutaway view](../images/02-cutaway.png)

![Exploded view](../images/03-exploded.png)

| No. | Part | What it does |
|---|---|---|
| 1 | One-piece T-shaped water block | The top plate and centre post are a single part. Water channels run down into the post |
| 2 | 8 compute chiplets | Arranged in a square ring |
| 3 | SRAM tier (4 pieces) | Shared cache, core-to-core passage, ledge that receives power |
| 4 | Cool seat | Where the post of the water block touches the SRAM |
| 5 | 9 HBM stacks | One sits under the hole. It is the coolest of the nine |
| 6 | Rim power columns | Support the ledge and carry core power up |
| 7 | Side power rails | High-voltage input for the cores only |
| 8 | Package base | HBM power and signals enter here |
| 9 | Water inlet and outlet | |
| 10, 11 | Parts used only in the options | Underside water plate, water ring around the HBM sides |
| 12, 13, 14 | Parts used only in the variants | Long die, small die, cooling rim on the ledge |

Every picture comes from [one model](../model/build_model.py). These are concept drawings with greatly exaggerated thickness so the layers can be seen. They are not to scale. We assumed 11×11 mm chiplets.

The SRAM tier is about 39.5×39 mm including the shelf for the power columns, larger than a lithography tool can print in one exposure (about 858 mm²). We therefore split it into four pieces, each with a corner touching the cool seat at the centre. The cores on the four edges bridge neighbouring pieces.

## 5. Where the heat goes

![Section: red and blue are heat, amber is core power, green is HBM power and signals](../images/04-section.png)

In the drawing, **red** is heat leaving through the cores, **blue** is heat leaving through the centre, **amber** is core power, and **green** is HBM power and signals.

The top plate and centre post are made as one part, not two<sup>†</sup>. With no joint between them, heat meets less resistance. The block cools more than the cores. **It also partly cools the SRAM and HBM below.**<sup>†</sup>

These results assume 60 W per core, 20 W per HBM stack and 40°C water.

| Case | HBM peak | Centre HBM average |
|---|---|---|
| Donut with the hole simply filled | 97.4°C | 93.1°C |
| T block, ordinary cold-plate level | 75.8°C | 61.7°C |
| **T block, microchannels (base design)** | **67.3°C** | **53.8°C** |
| Full 3×3, microchannels, same total power | 66.2°C | 63.4°C |

- **The centre benefits most.** The centre HBM runs about 10°C cooler than in a full 3×3.
- **The area right under the cores benefits only a little.** Heat moves well sideways inside HBM, but the stack is very thin. Most heat from the outer HBM still leaves through the cores.
- **The donut shape does not lower the peak temperature.** The microchannels did that.

So how can the cool spot at the centre be used? **By moving hot circuits there.** When we moved 80 W of heat from memory links, controllers and voltage converters from under the cores to under the centre post, the SRAM peak fell from 81°C to 69°C and the cores from 75°C to 63°C (ordinary cold-plate level). In exchange, the centre HBM warms to 77°C. On the cooling side, we think this is the donut's most useful advantage.

The microchannel performance we assumed (200,000 W per square metre per °C) is close to an estimate for a silicon microchannel cooler published in 2007 [1]. That device had only about a quarter of our area, though. Matching its performance would take about four times the water, roughly 5 litres per minute. At that flow the water cannot run straight across the plate in one pass, because the pressure needed would be about 21 bar. Split into six short zones, it falls to about 0.6 bar ([appendix H](madang-appendix.en.md)).

## 6. How power gets in

Stacking cores on memory is already being studied, and power is its biggest weakness. Power coming up from below has to pass through the memory, so much of the voltage is lost [2]. The **side power feed** in the idea is an answer to exactly this problem.

- **Core power comes from the sides.** The side rails take in 48 V and first step it down to about 6 V. The rim columns carry it up to the SRAM ledge, and the final step down happens right under the cores.
- **HBM power and signals come from below.** The two paths do not overlap, so the large core current does not pass through the HBM.

Sending 583 W, including the conversion loss, to the cores and SRAM takes about 12 A at 48 V, or about 97 A at 6 V. Half of the columns carry current in and half carry it back. With 52 columns on four sides, that is about 3.7 A each, or about 7.5 A with columns on two sides only ([appendix I](madang-appendix.en.md)). Crossing the tier at 6 V cost about 0.1% of the voltage, while sending 0.75 V directly cost nearly 8%. **Receiving a higher voltage at the sides is a precondition for this structure.**

The ledge is thin silicon and would crack easily without support underneath. The columns support it, and mold compound fills the space between them. At 90% conversion efficiency, the converters alone add about 58 W of heat. As much of the step-down as possible should happen at the rails, and converters inside the stack should sit where cooling is good.

### Using the overhanging edge

![Water block with a rim reaching down to the ledge](../images/09-ledge-rim.png)

HBM4-class stacks measure about 12.8×11 mm, wider than a core in one direction. Laid out as they are, the lower layers stick out about 2.2 mm past the cores on two sides. That space can serve cooling or power<sup>†</sup>.

- **Cooling:** lowering a rim of the water block (14) onto the two wide sides cuts the HBM peak from 68.8°C to 65.1°C. On the other two sides the cores and the HBM end at the same line, so there is no edge to cool.
- **Power:** feeding the cores from just the other two sides raises the voltage drop at 6 V only from 0.12% to 0.30%. Counting the columns, solder joints and shelf as well, it is 0.18% and 0.43%. The SRAM tier has to extend about 2 mm past the HBM there, so the columns have something to support.

We therefore think the best use is **cooling on the two wide sides and power on the other two** ([appendix C](madang-appendix.en.md)).

## 7. Options

### 7.1 A water ring around the HBM sides

![Water ring around the HBM sides](../images/06-option-ring.png)

This option adds a donut-shaped water ring (11) around the sides of the HBM<sup>†</sup>. The SRAM ledge passes over the ring, so core power can still come in from the sides.

The effect was small. The HBM peak fell from 67.3°C to 66.5°C, or from 75.8°C to 74.5°C with an ordinary cold plate. The HBM is only about 0.7 mm tall, so its sides add up to about 8% of the bottom area. That is why the base design uses the sides for power instead of cooling. If HBM gets taller, the ring becomes slightly more valuable.

### 7.2 Cooling the underside too

![Underside water cooling](../images/05-option-underside.png)

This option puts a water plate (10) under the HBM as well. It has the largest effect. The HBM peak falls from 67°C to 51°C, and stays at 61°C even at 150 W per core.

The problem is that it blocks the bottom, where power and signals enter. In principle it can work: **move every electrical path to the rim.** The rim columns bring everything up to the SRAM tier, which passes it up to the cores and down to the HBM. In exchange, the narrow rim limits the number of signals, and the HBM would have to be redesigned to take power and signals from above. Silicon cooling plates with electrodes running between the water channels have also been studied [3][4]. A version that solves this by flipping the HBM is worked out in the [text on the improved version](madang-improved.en.md).

### 7.3 Stacking low-power LPDDR instead of HBM

If heat is the problem, why not switch to low-power DRAM?<sup>†</sup> If memory power falls from 20 W to 10 W per stack, the peak temperature in the memory layer falls from 67°C to 59°C. Reducing memory power is one of the most effective ways to lower the temperature.

The name LPDDR alone does not solve it, though. One estimate puts the energy per bit of the DRAM itself, without links and wiring, at 4.6 pJ for HBM and 5.0 pJ for LPDDR5X, which is about the same (the figures come from products of different generations) [5]. Much of LPDDR's low power comes from its lower bandwidth. Two things are needed to gain from it.

- **Wide vertical connections.** Qualcomm's HBC goes this way. It stacks LPDDR5X on a compute die, and the company claims more than 5 times HBM4's bandwidth per watt. Samples of the first product are expected in the first half of 2027 [6].
- **Computing inside the memory.** Samsung's LPDDR5X-PIM has 614 GB/s of internal bandwidth, 8 times its external 76.8 GB/s [7]. Moving less data could save energy, but the material we saw gave no power figures.

LPDDR6 is said to be up to 21% more power-efficient than LPDDR5X [8]. That helps, but it falls well short of halving the power. We therefore keep HBM in the base design, where bandwidth matters, and propose **wide stacked LPDDR as a low-power variant for inference**.

### 7.4 A ring of two long dies and two small dies

![Ring made of two long dies and two small dies](../images/08-variant-2plus2.png)

Instead of eight small dies, this variant builds the ring from two long dies (12), each with three cores in a row, and two small dies (13)<sup>†</sup>. The long side is 32.8 mm, so that it fits within the 33 mm a lithography tool can print in one exposure.

| | 8 small dies | 2 long + 2 small |
|---|---|---|
| Die yield (0.1 defects per cm²) | 88.6% | 69.7% for the long die |
| Assembly yield (99% per part) | 81.0% | 84.3% |
| Average delay, ring only | 9.6 ns | 7.3 ns |
| Average delay, with the SRAM-tier route | 6.1 ns | 5.7 ns |
| HBM peak | 67.3°C | 68.4°C |

Communication and assembly improve, and die yield gets worse. If a long die with one faulty core can still be used with that core switched off, it wastes less silicon than the small dies. With the SRAM-tier route, the delay advantage shrinks to about 7%, so **the base design stays with eight small dies**. This variant is the better choice for a simpler design with no network in the SRAM tier ([appendix B](madang-appendix.en.md)).

### 7.5 A custom memory

HBM was designed to sit beside a GPU. What if we designed a memory from scratch to lie right under a compute layer?<sup>†</sup> Our sketch stacks only 4 to 8 thin DRAM layers, moves the base die's functions into the SRAM tier, and sends signals straight out of the top. With the cooling rim added, the memory power allowed at 85°C rises from 36 W to 77 W per stack.

The drawbacks are large. There is no standard part to buy, it would have to be developed with a DRAM maker, and capacity falls. Others are already trying to attach DRAM directly to logic, such as Samsung with zHBM and Micron with vHBM. So **standard HBM stays the base, and this is a long-term proposal** ([appendix D](madang-appendix.en.md)).

## 8. Which company's process would fit

This is our own opinion based only on public material, as of 27 December 2026. It does not imply any company's involvement or endorsement.

| Layer | Suggested combination | Alternative: all Samsung | Current status |
|---|---|---|---|
| Cores | TSMC N2P, later A16 | Samsung SF2P, later SF2Z | N2 entered volume production in Q4 2025. A16 has slipped to 2027 [9]. SF2Z, with backside power, is planned for 2027 [10] |
| SRAM tier | TSMC N5 or N3 class | Samsung 4 nm class | SRAM gains little from the newest nodes, so we chose an earlier one |
| Core-to-SRAM bonding | TSMC SoIC | Samsung 3D Cube-H | SoIC has reached a 6 µm pitch [11]. 3D Cube-H reportedly aims to finish development in early 2027 [12] |
| HBM | SK hynix HBM4E, run below full speed | Samsung HBM4 | SK hynix announced the start of 8-high HBM4E mass production on 27 December 2026 [13]. Samsung shipped HBM4 in February 2026 [14]. Micron is ramping HBM4 and sampling HBM4E [15] |
| Assembly | TSMC CoWoS | Samsung's own packaging | CoWoS is in production at 5.5 times the single-exposure size [16] |

**Our suggestion is TSMC with SK hynix.** One foundry could match the cores, SRAM tier, bonding and assembly, and SK hynix has said it uses TSMC logic processes for the base die starting with HBM4 [13]. **The alternative is Samsung.** Its strength is having logic, HBM and packaging in one company. Its weakness is that the key bonding technology is still in development.

**For the memory we pick HBM4E, but with its speed held down.** At full speed the HBM peak is 88°C with HBM4 and 113°C with HBM4E, including the heat of the voltage converters, both above 85°C. Held to 85°C, HBM4 delivers 1.80 TB/s per stack and HBM4E 2.17 TB/s. HBM4E moves more data for the same heat, but it runs at only about 55% of its full speed.

**Intel has the closest shipping example.** Xeon 6+ (Clearwater Forest) places 12 compute tiles made on 18A on top of 3 Intel 3 base tiles that hold the L3 cache [17]. It resembles the upper half of MADANG.

**No company offers these parts yet**, as far as we could find:

- a process that bonds logic and an SRAM tier across several HBM stacks at once
- high-voltage rim columns that bypass the HBM
- a one-piece water block that touches two surfaces at different heights

## 9. What already exists, and what is different

The individual parts are not new. These came first.

- **d-Matrix Raptor:** puts the compute die on top of DRAM and cools it from above. This is the closest example [18].
- **Qualcomm HBC:** stacks LPDDR on a compute die. The order is reversed, with the compute die under the DRAM [6].
- **imec's HBM-on-GPU study:** analysed HBM stacked on a GPU, and cut the peak temperature from 141.7°C to 70.8°C with several measures, including a lower clock and double-sided cooling [19].
- **AMD 9800X3D and Fujitsu MONAKA:** place an SRAM die under the cores [20][21].
- **An IBM patent filed in 2008:** opens a gap between the upper dies and lowers part of the lid through it to touch the die below. This is the closest to our water block.
- **A Google patent from 2019:** places the compute parts of a chip in a ring around a cooler centre, with a liquid-cooled plate on top. This is the closest to our ring.
- **A Georgia Tech and SK hynix study from 2025:** puts logic on HBM and feeds it at 6 V, stepped down near the logic. This is the closest to our power feed.

What MADANG adds is a combination: **cores in a ring, a one-piece water block that reaches through the hole to the SRAM, and sides reserved for core power.** We did not find this exact combination. We do not claim to be first, and our patent search was limited. The sources, the differences and what we could not open are in [appendix K](madang-appendix.en.md).

## 10. What we refined

| Idea | Refined to | Reason |
|---|---|---|
| Cooling blocks at the centre and on top | A one-piece T block with water channels | Removes the joint and carries away more heat |
| SRAM protects the HBM from heat | A data passage and buffer | Blocking the heat makes the HBM hotter |
| Power from the sides | High-voltage side feed for the cores only, HBM fed from below | Losses are large at low voltage |
| Heat "completely blocked", data "without delay" (wording in the first proposal) | Partly cooled, shorter distance | Removed because we could not verify it |

## 11. Weaknesses and limits

- **We may have set HBM power too low.** We chose 20 W from a published range of 15 to 30 W [22]. Without the heat of the voltage converters, the peak reaches 76°C at 30 W and passes 100°C at 60 W. Recalculated at HBM4 size with that heat included, HBM4 at full speed reaches 88°C and HBM4E 113°C, above the usual 85°C limit for DRAM. **Not being able to run the newest HBM at full speed is the biggest weakness of this design.**
- **Matching heights.** The one-piece block must touch the tops of the cores and the SRAM at the same time. How to absorb differences of tens of micrometres is an open problem.
- **Thermal expansion.** Copper and silicon expand by different amounts, so stress builds up around the centre post. A cooling block made of silicon is another candidate.
- **Water problems.** The channels must be split into short zones, or the pressure is far too high. How to feed those zones, and how to prevent clogging and leaks, is still open. The water also warms by about 2.6°C on its way. With the channel dimensions worked out, that costs only about 1% of the speed. The temperature of the incoming water matters far more: each extra 1°C takes about 0.57 TB/s off the nine stacks together. Cooling the water to 25°C lowers the HBM peak to 52°C, but condensation could form.
- **Side power.** The high-voltage columns, the strength of the ledge, and the heat and size of the converters are all unproven.
- **External signals.** The cores' external signals must go through the HBM or the rim. Both have drawbacks.
- **Assembly yield.** Attaching 8 chiplets, 4 SRAM pieces and 9 HBM stacks takes 21 bonds. Even at 99% success each, the chance that all succeed is 81%. The yield gained with small chiplets could be lost in assembly.
- **Limits of the model.** The temperature model does not include water flow or complex power maps. Water, power columns and network traffic were only estimated separately, with simple formulas ([appendix H to J](madang-appendix.en.md)). The numbers only show which way things move.

Three things should be checked first. Does the high-voltage side feed work? Can the block make good contact at two heights? Does HBM4E at reduced speed really stay under 85°C?

## 12. How we calculated

The temperatures and voltages in this post come from [thermal.py](../model/thermal.py) and [power.py](../model/power.py). This section shows what we solved, what we put in, and an example you can follow with a calculator.

### 12.1 Temperature: the equation we solved

We calculated the state after enough time has passed that temperatures no longer change. At every point, **the heat coming in plus the heat made there equals the heat going out.** Written as a formula, this is the steady heat conduction equation with heat sources.

![∂/∂x(k\_xy ∂T/∂x) + ∂/∂y(k\_xy ∂T/∂y) + ∂/∂z(k\_z ∂T/∂z) + q = 0](../images/eq/01-heat-equation.png)

- <i>T</i>: temperature (°C)
- <i>k<sub>xy</sub></i>, <i>k<sub>z</sub></i>: thermal conductivity sideways and vertically (W/mK). A larger value lets heat flow more easily. HBM is a stack of many DRAM layers, so heat flows far less easily in the vertical direction, and we keep the two apart
- <i>q</i>: heat made in 1 m³ (W/m³). It is the power of the cores, SRAM and HBM divided by the volume of each

### 12.2 Dividing it into small cells

To solve this on a computer, we divided the structure into small cells (the finite volume method). The structure is symmetric left to right and front to back, so we calculated only a quarter of it, 18×18 mm. That is 36×36 cells of 0.5 mm sideways and 18 layers vertically, 23,328 cells in all. The heat flowing between two neighbouring cells is proportional to their temperature difference.

![Q\_ab = G\_ab (T\_a − T\_b)](../images/eq/02-heat-flow.png)

<i>G</i> says how easily heat flows (W/K). For cells side by side we use the harmonic mean of the two conductivities. For cells above and below each other we add the thermal resistance of half of each cell in series.

![G\_side = 2 k\_a k\_b / (k\_a + k\_b) × t, G\_up = s² / (t\_a/2k\_a + t\_b/2k\_b)](../images/eq/03-conductance.png)

- <i>s</i>: cell size sideways (0.5 mm)
- <i>t</i>: layer thickness. For sideways flow, the area <i>s·t</i> is divided by the distance <i>s</i>, so only <i>t</i> remains

### 12.3 Heat taken away by the water

The temperature model does not calculate the water flow itself (a separate estimate is in [appendix H](madang-appendix.en.md)). Instead, a single number <i>h</i> says how much heat the water takes from 1 m² when the surface is 1°C hotter than the water.

![q″ = h (T\_s − T\_w), G\_w = s² / (1/h + t/2k)](../images/eq/04-water.png)

- <i>q″</i>: heat passing through 1 m² (W/m²)
- <i>T<sub>s</sub></i>, <i>T<sub>w</sub></i>: surface temperature and water temperature

For the top plate, we applied this formula to the whole top face. For the **centre post** in the base design, water also takes heat from a 0.05 mm copper layer directly above the contact layers (0.06 mm) that sit on the SRAM. We did not draw each channel. Their effect is included in <i>h</i>, given per unit of base area. With an ordinary cold plate, the post is solid copper. The underside has weak cooling, and no heat leaves through the outer sides.

### 12.4 Solving and checking

Balancing the heat in every cell gives a system of equations with 23,328 unknowns.

![Σ\_b G\_ab (T\_a − T\_b) + G\_w (T\_a − T\_w) = Q\_a, A θ = Q, θ = T − T\_w](../images/eq/05-system.png)

<i>Q<sub>a</sub></i> is the heat made in cell <i>a</i>, and <i>G<sub>w</sub></i> exists only for cells that touch the water or the outside air. We solved it with the conjugate gradient method until the error was one part in a billion. Then we checked two things.

- **Total heat:** the program stops if the 705 W going in and the heat coming out differ by more than 0.1%
- **Cell size:** halving the sideways cells to 0.25 mm changed the HBM peak of the base design by only 0.03°C

### 12.5 What we put in

| Item | Value | Basis |
|---|---|---|
| Core power | 60 W × 8 | Assumption |
| SRAM power | 5 W × 9 | Assumption |
| HBM power | 20 W × 9 | Chosen from the published range of 15 to 30 W [22] |
| HBM conductivity (sideways / vertical) | 100 / 7 W/mK | Measured values [23] |
| HBM height | 0.72 mm | Assumption. The standard's limit of 0.775 mm adds only about 0.6°C |
| Silicon / copper conductivity | 120 / 390 W/mK | Typical material values |
| Mold conductivity | 0.8 W/mK | Assumption |
| Bond layer between HBM and SRAM | 0.05 mm, 2 W/mK | Assumption |
| Bond layer between SRAM and cores | 0.01 mm, 2 W/mK | Assumption |
| Contact layer between cores and cooling block | 0.05 mm, 5 W/mK | Assumption |
| Thickness of SRAM / core / copper plate | 0.1 / 0.15 / 2 mm | Assumption |
| h of an ordinary cold plate | 50,000 W/m²K | Assumption |
| h of microchannels | 200,000 W/m²K | Close to a published estimate [1] |
| h and outside temperature at the underside | 100 W/m²K, 40°C | Assumption |
| Temperature of the water entering the chip | 40°C | Assumption |

Dies are 11×11 mm on a 12 mm pitch. For the case with an insulating layer, we replaced the bond layer between HBM and SRAM with a layer of 0.1 mm and 0.3 W/mK.

### 12.6 A worked example by hand

Let us work out the temperature at the bottom of an outer HBM stack in the base design, assuming heat flows straight up only. The die area is 0.000121 m². Heat per 1 m² is 165,000 W for HBM, 41,000 W for SRAM and 496,000 W for the core, 702,000 W in total. The temperature rise across each layer is **heat per 1 m² × thickness ÷ conductivity**.

| Layer (bottom to top) | Calculation | Temperature difference |
|---|---|---|
| Inside the HBM | 165,000 × 0.00072 ÷ (2 × 7) | 8.5°C |
| Bond layer between HBM and SRAM | 165,000 × 0.00005 ÷ 2 | 4.1°C |
| SRAM | 186,000 × 0.0001 ÷ 120 | 0.2°C |
| Bond layer between SRAM and core | 207,000 × 0.00001 ÷ 2 | 1.0°C |
| Core | (455,000 × 0.00005 + 702,000 × 0.0001) ÷ 120 | 0.8°C |
| Contact layer | 702,000 × 0.00005 ÷ 5 | 7.0°C |
| Copper plate | 702,000 × 0.002 ÷ 390 | 3.6°C |
| Water | 702,000 ÷ 200,000 | 3.5°C |
| **Total** |  | **28.7°C** |

- The HBM is divided by 2 because its heat does not all enter at the bottom. It is made evenly over the full height
- The SRAM carries the heat of the HBM plus half of its own
- We assumed the core's heat is made in its lowest 0.05 mm. That layer therefore carries the heat from below plus half of the core's heat

Adding 28.7°C to the 40°C water gives **68.7°C**. The model's answer is **67.3°C**, 1.4°C lower, because in the model heat also spreads sideways and about 3 W leaves through the underside. With an ordinary cold plate, the hand calculation gives 79.3°C and the model 75.8°C, a larger gap. The weaker the cooling, the more heat spreads sideways in the copper plate.

The table also shows where to improve. The inside of the HBM (8.5°C) and the contact layer (7.0°C) are the biggest steps.

### 12.7 Voltage drop

We used the same method for electricity. A 36×36 mm copper sheet fed from its four sides is divided into 144×144 cells of 0.25 mm.

![(1/R\_s)(∂²V/∂x² + ∂²V/∂y²) + J = 0, R\_s = ρ/d](../images/eq/06-voltage.png)

- <i>V</i>: voltage lost between the edge and that point
- <i>J</i>: current drawn by the cores per 1 m² (A/m²)
- <i>R<sub>s</sub></i>: sheet resistance of the copper. Resistivity <i>ρ</i> (1.72×10⁻⁸ Ωm) divided by thickness <i>d</i> (20 µm) gives 0.00086 Ω

Current goes in and comes back, so we multiply the result by 2. This can also be estimated by hand. One core at 0.75 V draws 60 ÷ 0.75 = 80 A. If that current enters from one side only and is used evenly over a 12×12 mm cell, the drop is as follows.

![2 × R\_s I / 2 = 2 × 0.00086 × 80 / 2 ≈ 0.069 V](../images/eq/07-voltage-example.png)

The hand calculation gives 69 mV and the model 59 mV, because in the model some current also arrives through the copper of neighbouring cells. Column and contact resistance are set to zero, so this is more optimistic than reality.

### 12.8 Other notes

- Nine 8-high 32 GB HBM4E stacks hold 288 GB. Held to 2.17 TB/s each to stay at 85°C, they add up to about 20 TB/s. These are not performance claims
- The temperatures above use a 12 mm pitch and 11×11 mm HBM. At HBM4's real size (about 12.8×11 mm), the base design's 67.3°C becomes 68.8°C
- The 58 W lost in voltage conversion is left out of the temperatures in this text unless a sentence says it is included. Added to the SRAM tier right under the cores, it raises 68.8°C to 70.0°C. The bandwidth held to 85°C does include it
- We also include a [check](../model/sensitivity.txt) that the ordering holds when the assumptions change

## 13. Rough size, cost and performance

**All of this is a paper estimate.** Inputs and working are in [appendix E to G](madang-appendix.en.md) and [`product.py`](../model/product.py).

- **Size:** eight 11×11 mm compute dies (968 mm²), four SRAM pieces (1,540 mm²) and nine HBM4E stacks. The whole stack is about 39.5×39 mm and about 1.1 mm tall. We assumed a package of about 75×75 mm.
- **Cost:** about USD 8,400 to USD 33,100 in parts and assembly per unit, with a middle case of about USD 19,800. HBM is about three quarters of the parts cost. Design, masks, verification and early production losses are not included, and this is not a selling price.
- **Performance:** 288 GB of memory, 20 TB/s of bandwidth and 6.6 PFLOPS of 8-bit compute at about 1 kW.

| | Bandwidth | FP8 compute | Power | 70B model, generating for 64 users | Prompt processing |
|---|---|---|---|---|---|
| **MADANG (paper estimate)** | 19.5 TB/s | 6.6 PF | 1,002 W | 7,691 tokens/s | 23,259 tokens/s |
| NVIDIA B200 (1,200 W version) | 8.0 TB/s | 5.0 PF | 1,200 W | 3,156 | 17,705 |
| NVIDIA Rubin | 22.0 TB/s | 17.5 PF | 2,300 W | 8,680 | 61,969 |
| AMD MI455X | 23.3 TB/s | 20.1 PF | 2,500 W | 9,193 | 71,282 |

The other chips' figures are public specifications checked on 27 December 2026, except Rubin's power, which was reported by an analyst site. All token rates come from the same formula. None is a measurement.

**This does not mean MADANG is better.** Total compute is about a third of the newest chips, and MADANG falls far behind when processing long prompts. It looks better in generation per kilowatt, but that sets a paper estimate against products' maximum power, so it can't be taken at face value. There is no software either. The use that suits this structure is **token generation, where bandwidth matters most**.

## Sources

1. Electronics Cooling (2007). [A practical implementation of silicon microchannel coolers](https://www.electronics-cooling.com/2007/11/a-practical-implementation-of-silicon-microchannel-coolers/)
2. Sharda et al., IEEE JXCDC 11 (2025), [DOI 10.1109/JXCDC.2025.3617298](https://doi.org/10.1109/JXCDC.2025.3617298)
3. Brunschwiler et al., IBM, ITherm 2018. [Dual-side heat removal](https://research.ibm.com/publications/dual-side-heat-removal-by-silicon-cold-plate-and-interposer-with-embedded-fluid-channels)
4. Dembla, Zhang, Bakir, Georgia Tech, IEEE-NANO 2012. High aspect ratio TSVs in micropin-fin heat sinks for 3D ICs
5. [TokenJoule, arXiv 2611.31509](https://arxiv.org/pdf/2611.31509)
6. ServeTheHome (2026-11-02). [Qualcomm validates HBC stacked memory](https://www.servethehome.com/qualcomm-validates-hbc-stacked-memory-ahead-of-2027-dragonfly-ai250-sampling/)
7. ServeTheHome (2026). [Samsung LPDDR5X-PIM at Hot Chips 2026](https://www.servethehome.com/samsung-lpddr5x-pim-at-hot-chips-2026/)
8. TrendForce (2026-09-23). [Samsung LPDDR6 validation](https://www.trendforce.com/news/2026/09/23/news-samsungs-lpddr6-passes-industry-first-snapdragon-validation-at-10-7-gbps-galaxy-s27-may-split-memory-tiers/)
9. TechSpot, [TSMC N2 volume production](https://www.techspot.com/news/110755-tsmc-2nm-n2-process-officially-enters-volume-production.html); TrendForce (2026-04-23), [A16 moved to 2027](https://www.trendforce.com/news/2026/04/23/news-tsmc-unveils-latest-roadmap-a12-a13-set-for-2029-without-high-na-euv-a16-volume-production-delayed-to-2027/)
10. Tom's Hardware (2026). [Samsung's fab roadmaps examined](https://www.tomshardware.com/tech-industry/samsungs-fab-roadmap-examined)
11. Tom's Hardware (2026). [TSMC SoIC roadmap](https://www.tomshardware.com/tech-industry/semiconductors/tsmc-soic-3d-stacking-roadmap-outlines-path-from-6-micron-pitches-today-to-4-5-micron-in-2029-fujitsus-monaka-cpu-to-benefit-from-face-to-face-chiplet-stacking)
12. TrendForce (2026-11-11). [Samsung 3D Cube-H](https://www.trendforce.com/news/2026/11/11/news-samsung-reportedly-eyes-early-2027-for-3d-cube-h-advanced-packaging-development-featuring-hybrid-bonding/)
13. SK hynix (2026-12-27). [Mass production of HBM4E](https://news.skhynix.com/en/mass-production-hbm4e/); SK hynix (2026-04-23), [TSMC Technology Symposium 2026](https://news.skhynix.com/en/tsmc-technology-symposium-2026/)
14. Samsung (2026-02-12). [Commercial HBM4 shipment](https://news.samsung.com/global/samsung-ships-industry-first-commercial-hbm4-with-ultimate-performance-for-ai-computing)
15. Micron (2026-12-17). [Fiscal Q1 2027 prepared remarks](https://s25.q4cdn.com/621799436/files/doc_financials/2027/q1/Q1FY27-Prepared-Remarks.pdf)
16. TSMC (2026-04-22). [2026 North America Technology Symposium](https://pr.tsmc.com/english/news/3302)
17. Tom's Hardware (2026-06-01). [Intel Xeon 6+ Clearwater Forest](https://www.tomshardware.com/pc-components/cpus/intel-xeon-6-clearwater-forest-puts-18a-in-the-data-center-with-up-to-288-cores-576-mb-of-l3-cache-new-xeon-6990e-is-30-percent-faster-per-thread-than-192-core-amd-epyc-9965-says-intel)
18. Tom's Hardware (2026). [d-Matrix stacks its accelerator on custom DRAM](https://tomshardware.com/tech-industry/semiconductors/d-matrix-stacks-its-ai-accelerator-directly-on-custom-dram-for-100-tbs-per-card)
19. IEEE Spectrum. [HBM on GPU, imec at IEDM](https://spectrum.ieee.org/hbm-on-gpu-imec-iedm)
20. Chips and Cheese. [AMD 9800X3D](https://chipsandcheese.com/p/amds-9800x3d-2nd-generation-v-cache)
21. Tom's Hardware. [Fujitsu MONAKA](https://www.tomshardware.com/pc-components/cpus/fujitsus-monaka-cpu-stacks-its-entire-cache-on-a-separate-5nm-die-and-narrows-to-256-bit-sve2)
22. Electronics Cooling (2026-11). [Thermal management of HBM stacks under direct liquid cooling](https://www.electronics-cooling.com/2026/11/thermal-management-of-high-bandwidth-memory-stacks-in-ai-accelerators-under-direct-liquid-cooling/)
23. [HBM thermal conductivity, arXiv 2303.06785](https://arxiv.org/abs/2303.06785)

Sources for the delay part of section 3, the edge part of section 6, and sections 7.4, 7.5 and 13 (number 24 onward) are in the [appendix](madang-appendix.en.md#sources).

## Licence

Text, images and model code are under [CC BY-NC 4.0](../LICENSE).

Contact: [dsclub2023@gmail.com](mailto:dsclub2023@gmail.com)
