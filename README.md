# MADANG: a 3D AI accelerator with an empty centre

**English** | [中文](README.zh.md) | [한국어](README.ko.md) | [日本語](README.ja.md) | [**Read the long version**](docs/madang-long.en.md) | [Appendix](docs/madang-appendix.en.md) | [**Improved version**](docs/madang-improved.en.md)

> What if we took the centre core out of an AI chip and lowered a water block into its place?

<sub>Idea, its reasons and part of the research: [tak2](https://github.com/tak2-08) (19, no formal training in this field) · Formulas, text, calculations, drawings and the rest of the research: Claude · † tak2's idea</sub>

<picture>
  <source type="image/avif" srcset="images/madang-film.avif">
  <img alt="Animated product film: a server rack, a tray of eight modules, the cover lifting, water in the fine channels, the package coming apart layer by layer, the heat being solved, a language model running, and the two designs side by side as the water gets warmer" src="images/madang-film.webp">
</picture>

<sub>The improved version pictured as a product, from the server rack down to the water channels. Concept only: the numbers are paper estimates from the [shared model](model/), and nothing is to scale. [Watch in high quality (MP4, 45 MB)](https://github.com/tak2-08/madang-3d-accelerator/raw/main/images/madang-film.mp4) · [How it was made](model/film/)</sub>

Stacking compute cores right on top of memory shortens the data path. But heat gets trapped, and power has to pass up through the memory. **MADANG** is a proposal to tackle both problems by arranging eight cores in a square ring and leaving the centre empty. The name comes from the courtyard at the heart of a traditional Korean house.

**This is a concept proposal.** There is no real chip, and the numbers come from a [simple model we share here](model/). The drawings are not to scale.

## Technical summary

These are paper estimates from the [shared model](model/). Nothing has been built or measured.

- **Build:** eight compute chiplets in a ring, a one-piece water block over the top and into the centre, an SRAM tier, and nine HBM4E stacks (288 GB)
- **Heat:** the hottest point in the HBM is 67.3°C at 705 W with 40°C water entering the chip, against 75.8°C with an ordinary cold plate. A full 3×3 with the same total power peaks at about the same temperature, but its centre HBM runs about 10°C hotter
- **Memory:** 19.5 TB/s with the HBM held to 85°C, at about 1,002 W for the whole chip. This is for water entering the chip at 40°C. If the building's facility water is at 40°C (ASHRAE W40), about 45°C reaches the chip and this falls to 16.7 TB/s
- **Compute:** 6.6 PFLOPS (FP8), assuming the power efficiency of today's chips
- **Power and data paths:** about 29% less voltage drop than a full 3×3, and an average core-to-core delay of 6.1 ns instead of 9.6 ns thanks to the SRAM tier
- **Main weakness:** total compute is about a third of the newest accelerators, so long prompts are slow. The bonding, the contact at two heights and the water flow have not been tested on real parts

<picture>
  <source type="image/avif" srcset="images/madang-tour.avif">
  <img alt="30-second animated tour: the layers come apart, the ring of eight cores and its empty centre, the water block coming down, heat and power paths" src="images/madang-tour.webp">
</picture>

<sub>30-second tour, drawn from the same 3D model as the pictures below. Not to scale. [Download the sharper video (MP4, 4 MB)](https://github.com/tak2-08/madang-3d-accelerator/raw/main/images/madang-tour.mp4)</sub>

## tak2's idea

> "Eight small cores are combined into one large, square, donut-shaped core. A cooling block sits in its centre, and another sits on top of the combined core. Power is supplied from the sides of the large core. Beneath the core, SRAM serves as a data passage while also protecting the HBM from the core's heat, and beneath the SRAM is the HBM."<sup>†</sup>

**Korean original:**

> "8개 작은 코어 합친 큰 네모 도넛형 코어가 있고, 그 중앙에는 쿨링 블록이, 합친 큰 코어 상단에도 쿨링 블록이, 큰 코어 사이드로는 전력 공급이, 코어 하단에는 sram이 데이터 통로 역할을 해주면서 동시에 hbm을 코어 열기로 보호하며, sram 아래에는 hbm이."

The full [first proposal](docs/original-proposal.en.md) is also here in translation.

## Structure

![Cutaway view](images/02-cutaway.png)

- **Top and centre (1):** a one-piece T-shaped block with water channels<sup>†</sup>
- **Ring (2):** 8 compute chiplets. The centre cell of the 3×3 goes to cooling
- **Middle (3):** an SRAM tier that serves as data passage, shared cache and the ledge that receives side power
- **Bottom (5):** 9 HBM stacks

Heat leaves through the top and centre, core power enters from the sides (6, 7), and HBM power and signals use the bottom. The key is that these paths stay out of each other's way.

![Section: red and blue are heat, amber is core power, green is HBM power and signals](images/04-section.png)

## Why a donut shape

1. **Every core touches an outer edge**, so side power does not travel far. The voltage drop was about 29% smaller than in a full 3×3 with the same total power.
2. **Heat from the lower layers has another way out.** Some of the SRAM and HBM heat leaves without passing through a hot core.
3. **The water block has room to reach down** and touch the SRAM directly.

The cost is one compute cell, and cores on opposite sides end up slightly farther apart.

## Why SRAM in between

The first reason is **data**. The SRAM holds data fetched ahead from the HBM and bridges the cores across the hole. In our calculation that route cuts the average core-to-core delay from 9.6 ns to 6.1 ns<sup>†</sup>. The second was **protecting the HBM**, but our calculation showed that SRAM is closer to a buffer that spreads heat than a shield that blocks it. Adding an insulating layer actually made the HBM hotter.

## How much cooler it gets

HBM peak temperature under the same conditions (705 W in total, 40°C water):

| Configuration | HBM peak |
|---|---|
| T block, ordinary cold-plate level | 75.8°C |
| **T block, microchannels (base design)** | **67.3°C** |
| Base design + water ring around the HBM sides<sup>†</sup> | 66.5°C |
| Base design + half the memory power (assumes low-power LPDDR)<sup>†</sup> | 59.0°C |
| Base design + underside water cooling | 51.4°C |

The T block cools more than the cores. **It also partly cools the SRAM and HBM below.**<sup>†</sup> The centre HBM runs about 10°C cooler than in a full 3×3. The effect is small right under the cores, though, and at equal total power the peak itself is similar to a full 3×3 (66.2°C).

The equations we solved, the values we put in and a worked example by hand are in [section 12 of the long version](docs/madang-long.en.md#12-how-we-calculated).

## What else we studied

- **Two long dies + two small dies**<sup>†</sup>: building the ring from four pieces improves communication and assembly but lowers die yield. The base design stays with eight small dies.
- **The overhanging edge**<sup>†</sup>: bringing the water block down onto the two sides that stick out past the cores cools the HBM by about 4°C more. The other two sides are for power.
- **Memory:** we pick HBM4E, with its speed held down to stay at 85°C. A thin memory made for this position<sup>†</sup> is a long-term proposal.

## Size, cost and performance (paper estimate)

The compute dies total 968 mm² and the chip draws about 1 kW. We put parts and assembly at about USD 8,400 to USD 33,100 (middle case USD 19,800), most of it HBM. Bandwidth, at 20 TB/s, is close to the newest accelerators, but **total compute is about a third of theirs, so it falls far behind when processing long prompts.** It is best suited to token generation. The comparison is in [section 13 of the long version](docs/madang-long.en.md#13-rough-size-cost-and-performance), and the working is in the [appendix](docs/madang-appendix.en.md).

## Improved version: flip the HBM and cool it from below too

<picture>
  <source type="image/avif" srcset="images/madang-improved-tour.avif">
  <img alt="30-second animated tour of the improved version: assembled view, layers coming apart with the flipped HBM and the lower water plate, a section with heat leaving both ways, and the two versions side by side" src="images/madang-improved-tour.webp">
</picture>

<sub>30-second tour of the improved version. Not to scale. [Download the sharper video (MP4, 4 MB)](https://github.com/tak2-08/madang-3d-accelerator/raw/main/images/madang-improved-tour.mp4)</sub>

![Sections of the original (A) and the improved version (B)](images/imp-04-before-after.png)

The biggest weakness of the structure above is that the HBM heats up first and runs at only about 54% of its full speed. The improved version, proposed by Claude, flips the HBM so that its signals and power go up into the SRAM tier, and puts a second water plate on the freed underside. The core ring, the T-shaped water block and the SRAM tier stay.

- **Memory:** with the same 40°C water, 19.5 TB/s becomes 36.0 TB/s, and the HBM peak falls from 85°C to 66°C
- **Speed:** for 64 users at once, 7,691 tokens per second become 14,203
- **The price:** power rises from 1,002 W to 1,338 W and the estimated cost by about 6%. The side columns carry twice the current, water runs under the chip, and a flipped HBM is not a standard part

These are paper estimates as well. The dimensions and fabrication of the water block and the results for each ASHRAE class are in the [text on the improved version](docs/madang-improved.en.md).

## Who could make it

This is our own opinion based only on public material, and we have no connection to these companies. We suggest **TSMC** (N2P cores, SoIC bonding, CoWoS assembly) with **SK hynix** HBM4E. The alternative is **Samsung**, which has logic, HBM and packaging in one company. We have not found a public process that bonds logic and an SRAM tier across several HBM stacks at once.

## What we don't know yet

- Whether the high-voltage side feed and the ledge would hold up in practice
- Whether a one-piece block can make good contact with cores and SRAM at different heights
- Whether the HBM stays under 85°C if it uses more than we assumed (20 W per stack). HBM4E at full speed reaches 113°C

Chips that put a compute die on top of DRAM already exist. What MADANG adds is the combination of a ring layout, one-piece cooling that reaches down through the centre, and a side feed reserved for the cores. Prior work, a process comparison, options and sources are in the [long version](docs/madang-long.en.md).

---

Text, images and code: [CC BY-NC 4.0](LICENSE).

Contact: [dsclub2023@gmail.com](mailto:dsclub2023@gmail.com)
