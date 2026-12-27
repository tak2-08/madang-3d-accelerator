# MADANG: a 3D AI accelerator with an empty centre

**English** | [中文](README.zh.md) | [한국어](README.ko.md) | [日本語](README.ja.md) | [**Read the long version**](docs/madang-long.en.md)

> What if we took the centre core out of an AI chip and lowered a water block into its place?

![Cutaway view](images/02-cutaway.png)

Stacking compute cores right on top of memory shortens the data path. But heat gets trapped, and power has to climb through the memory. **MADANG** proposes tackling both problems by arranging eight cores in a square ring and leaving the centre empty. The name comes from the courtyard at the heart of a traditional Korean house.

**This is a concept proposal.** There is no real chip, and the numbers come from a [simple model we share here](model/). The drawings are not to scale.

## The original idea

> "9개 작은 코어 합친 큰 네모 도넛형 코어가 있고, 그 중앙에는 쿨링 블록이, 합친 큰 코어 상단에도 쿨링 블록이, 큰 코어 사이드로는 전력 공급이, 코어 하단에는 sram이 데이터 통로 역할을 해주면서 동시에 hbm을 코어 열기로 보호하며, sram 아래에는 hbm이."

*Translation: "There is a big square donut-shaped core made of 9 small cores combined. A cooling block sits in its centre, and another cooling block sits on top of the combined core. Power comes in from the sides of the big core. Under the core, SRAM acts as the data passage and at the same time protects the HBM from the core's heat. Under the SRAM is the HBM."*

## Structure

- **Top and centre (1):** a one-piece T-shaped block with water channels
- **Ring (2):** 8 compute chiplets. The centre cell of the 3×3 goes to cooling
- **Middle (3):** an SRAM tier that serves as data passage, shared cache and the ledge that receives side power
- **Bottom (5):** 9 HBM stacks

Heat leaves through the top and centre, core power enters from the sides (6, 7), and HBM power and signals use the bottom. The key is that these paths stay out of each other's way.

![Section: red and blue are heat, amber is core power, green is HBM power and signals](images/04-section.png)

## Why a donut

1. **Every core touches an outer edge**, so side power does not travel far. The voltage drop was about 29% smaller than in a full 3×3 with the same total power.
2. **Heat from the lower layers gets an exit.** Some of the SRAM and HBM heat leaves without passing through a hot core.
3. **The water block gets a seat** where it touches the SRAM directly.

In exchange, one compute cell is given up, and cores on opposite sides end up slightly farther apart.

## Why SRAM in between

The first reason is **data**. The SRAM holds data fetched ahead from the HBM and bridges the cores across the hole. The second was **protecting the HBM**, but our calculation showed that SRAM is closer to a buffer that spreads heat than a shield that blocks it. Adding an insulating layer actually made the HBM hotter.

## How cool does it get

HBM peak temperature under the same conditions (705 W in total, 40°C water):

| Configuration | HBM peak |
|---|---|
| T block, ordinary cold-plate level | 75.8°C |
| **T block, microchannels (base design)** | **67.3°C** |
| Base design + water ring around the HBM sides | 66.5°C |
| Base design + half the memory power (assumes low-power LPDDR) | 59.0°C |
| Base design + underside water cooling | 51.4°C |

The T block cools more than the cores. **It also partly cools the SRAM and HBM below.** The centre HBM runs about 10°C cooler than in a full 3×3. The effect is small right under the cores, though, and at equal total power the peak itself is similar to a full 3×3 (66.3°C).

The equations we solved, the values we put in and a worked example by hand are in [section 12 of the long version](docs/madang-long.en.md#12-how-we-calculated).

## Who could make it

This is our own opinion based only on public material, and we have no connection to these companies. We suggest **TSMC** (N2P cores, SoIC bonding, CoWoS assembly) with **SK hynix** HBM. The alternative is **Samsung**, which has logic, HBM and packaging in one company. We have not found a public process that bonds logic and an SRAM tier across several HBM stacks at once.

## What we don't know yet

- Whether the high-voltage side feed and the ledge would hold up in practice
- Whether a one-piece block can make good contact with cores and SRAM at different heights
- Whether the HBM stays under 85°C if it uses more than we assumed (20 W per stack). At 60 W it passes 100°C

Putting a compute die on top of DRAM already exists. What MADANG adds is the combination of a ring layout, one-piece cooling that reaches down through the centre, and a side feed reserved for the cores. Prior work, a process comparison, options and sources are in the [long version](docs/madang-long.en.md).

---

Text, images and code: [CC BY-NC 4.0](LICENSE). The core idea is by tak2-08. AI helped with the research, calculations, drawings and writing.

Contact: [dsclub2023@gmail.com](mailto:dsclub2023@gmail.com)
