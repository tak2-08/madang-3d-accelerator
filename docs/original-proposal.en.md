# MADANG: A 3D sandwich, donut-shaped, high-bandwidth AI accelerator architecture

[Long version](madang-long.en.md) | **English** | [中文](original-proposal.zh.md) | [한국어](original-proposal.ko.md) | [日本語](original-proposal.ja.md)

<sub>Proposal: [tak2](https://github.com/tak2-08) · Translation and editing: Claude</sub>

> **This is tak2's first proposal, written before the calculations.** Some points changed later, such as the SRAM as a heat shield, the peak temperature, and the two separate cooling blocks. For the current conclusions, see [section 10 of the long version](madang-long.en.md#10-what-we-refined).

## 0. The idea

> "Eight small cores are combined into one large, square, donut-shaped core. A cooling block sits in its centre, and another sits on top of the combined core. Power is supplied from the sides of the large core. Beneath the core, SRAM serves as a data passage while also protecting the HBM from the core's heat, and beneath the SRAM is the HBM."

## 1. Overview

This is a next-generation 3D semiconductor packaging architecture. It combines a **donut-shaped chiplet array**, a **three-tier vertical hybrid stack (cores, SRAM, HBM)** and a **dual cooling system** to solve four physical bottlenecks of existing AI accelerators at once: limited memory bandwidth, concentrated heat, voltage drop and falling chip yield.

## 2. Physical structure and design of each tier

```text
              (1) TOP COOLING BLOCK
  +---------------+-----------------------+---------------+
  |               |                       |               |
  |  (2) CORES    |  (3) CENTRE COOLING   |  (2) CORES    | <-- (4) POWER
  |               |                       |               |
  +-------+-------+-----------+-----------+-------+-------+
          |                   |                   |
  +-------+-------------------+-------------------+-------+
  |  (5) SRAM                                             |
  +---------------------------+---------------------------+
                              |  (6) TSV
  +---------------------------+---------------------------+
  |  (7) HBM                                              |
  +-------------------------------------------------------+
```

1. Large top cooling block: absorbs heat across the whole upper face
2. Core chiplets: donut arrangement
3. Centre cooling block: concentrated absorption of the inner heat
4. Power supplied from the four outer sides
5. Middle tier, ultra-wide SRAM: ultra-fast cache + shield that keeps heat from the HBM
6. Tens of thousands of vertical passages (TSVs)
7. Bottom tier, high-capacity HBM: stacked DRAM, kept at or below 85°C

* **Upper tier: a "square donut" array of 8 small core chiplets**
  * Instead of one huge monolithic die, several small compute core chiplets are placed around the outside like squares on a board, and the very centre is left empty to form a donut.
  * **Power supply (side feed):** every chiplet is next to the outer edge, so power is supplied directly from all four sides, which shortens the distance it travels.
* **Cooling: "dual cooling blocks" on top and at the centre**
  * A **large top cooling block** covering the upper face of the core chiplets and a **centre cooling block** inserted into the empty middle of the donut absorb heat from the top and the inner side of the cores at the same time.
* **Middle tier: ultra-wide SRAM buffer and thermal shield**
  * One or two layers of SRAM, which has a high heat limit (about 105°C), are placed right under the cores.
  * **Data hub:** it prefetches the weights coming up from the HBM below, and serves as the passage for ultra-fast communication between the core chiplets above and as a shared cache (L3/L4).
  * **Heat buffer:** it is the first to absorb and spread the residual heat heading down from the cores, protecting the HBM below.
* **Bottom tier: high-capacity HBM (stacked DRAM)**
  * Thanks to the heat-blocking effect of the SRAM in the middle tier, it operates in a stable environment at or below its allowed limit (85°C).
  * Connected directly to the SRAM over an ultra-wide link of through-silicon vias (TSVs), it supplies huge amounts of model data to the compute cores without delay.

## 3. The four core engineering problems it solves

1. **Better manufacturing yield and unit cost:** small core chiplets are produced separately and only good ones are selected for assembly, which resolves the defect rate problem of large chips.
2. **Suppressed voltage drop (IR drop):** the cores are spread thinly in a donut with an empty centre, which minimises the resistive distance from the power supply at the outer sides to the innermost ends of the cores.
3. **No concentrated heat, and protected memory:** a double line of defence, dual cooling at the top and centre plus the SRAM thermal shield in the middle tier, completely blocks the heat of high-power computing from reaching the HBM, which tolerates less heat.
4. **No memory bandwidth bottleneck:** a direct vertical `HBM → SRAM → core` pipeline across the entire bottom face removes the external interconnect bottleneck.
