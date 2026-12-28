# MADANG appendix: communication, layout, memory, cost, performance

[Long version](madang-long.en.md) | **English** | [中文](madang-appendix.zh.md) | [한국어](madang-appendix.ko.md) | [日本語](madang-appendix.ja.md)

This appendix gives the detail behind figures the long version states briefly. **All of it is a paper estimate**, not the result of a real chip or a detailed simulation. In the tables, "sourced" means the value comes from public material and "assumed" means we chose it. Sources 1 to 23 are in the [long version](madang-long.en.md#sources), and 24 onward are at the end of this page.

## A. Core-to-core communication

Code: [`noc.py`](../model/noc.py)

![Two routes between cores](../images/07-core-routes.png)

A (red) goes round the ring from core to core. B (blue) crosses under the post in the SRAM tier.

### A.1 Distance

| Layout | Average number of cells |
|---|---|
| Full 3×3, 9 cores | 72 ÷ 36 = 2.00 |
| Ring, 8 cores | 64 ÷ 28 = 2.29 |
| Ring + route under the post | 60 ÷ 28 = 2.14 |

Counted in cells, the gain is small. What matters more is **how many die boundaries a signal crosses**. Round the ring it changes dies at every cell. Within one SRAM piece it does not.

### A.2 Inputs

| Item | Delay | Energy | Basis |
|---|---|---|---|
| Wire inside a die | 0.10 ns per mm | 0.10 pJ/bit per mm | Delay assumed, energy sourced [27] |
| One router | 1.0 ns | Not included | Assumed |
| Crossing a die boundary | 2.0 ns | 0.25 pJ/bit | Target values, sourced [25] |
| One tier up or down | 0.4 ns | 0.05 pJ/bit | Our estimate from [20][26] |
| SRAM read | 3.6 ns | 1.6 pJ/bit | Delay sourced [28], energy converted from [27] |
| HBM read | 344 ns | 3.44 pJ/bit | Sourced [29][30], the whole path as measured from a GPU |

### A.3 A worked example

One cell is 12 mm, so 1.2 ns of wire plus 1.0 ns of router makes **2.2 ns**.

- **To a neighbouring core, directly:** 2.2 + 2.0 for the boundary = 4.2 ns
- **To the opposite edge, round the ring:** 4 cells × 4.2 = 16.8 ns
- **To the opposite edge, under the post:** 2 cells × 2.2 + 0.8 for going down and up + 2.0 between SRAM pieces at the centre = 7.2 ns

No core sits above the centre to join the four pieces there, so they need a direct link of their own. The 2.0 ns above is for that link.

### A.4 Results

| Layout | SRAM-tier route | Average | Worst | Average energy |
|---|---|---|---|---|
| 8 small dies | No | 9.60 ns | 16.8 ns | 3.31 pJ/bit |
| **8 small dies** | **Yes** | **6.11 ns** | **11.2 ns** | **2.75 pJ/bit** |
| 2 long + 2 small | No | 7.31 ns | 12.8 ns | 3.03 pJ/bit |
| 2 long + 2 small | Yes | 5.71 ns | 10.4 ns | 2.70 pJ/bit |

These are times for a single signal with no congestion. Real products are slower. INTACT, a research chip with a network in the layer below its chiplets, took 7.2 ns to reach the next chiplet and 15.2 ns to cross 25 mm [24]. The **direction of the difference** is therefore more useful than the absolute values.

### A.5 Shorter routes and fewer trips

The SRAM tier has two separate effects.

1. **Routes get shorter.** This is what the table above shows.
2. **There are fewer trips to the HBM.** When eight cores use the same data, reading it from the HBM eight times costs 27.5 pJ per bit. Reading it once, leaving it in the SRAM and sharing it out costs 15.4 pJ, about 44% less. The wait also drops from 344 ns to somewhere between a few and a dozen or so nanoseconds.

| Work | Benefit |
|---|---|
| Sending the same weights to several cores | Large: read once, then share |
| Summing the cores' partial results (all-reduce) | Large: a language model does this twice per layer for every token [31] |
| Several cores reading a shared KV cache | Some, but only for the part that fits in the SRAM |
| Each core streaming different data from the HBM | Almost none: HBM bandwidth decides |
| Small signals between neighbours | A little if they only pass through the SRAM-tier wiring, a loss if they are stored in the SRAM (see below) |

### A.6 Limits

- **SRAM access takes time too.** Writing data to the SRAM for a neighbour to read back takes 10.2 ns, against 4.2 ns over a direct link.
- **Passing through without storing is faster than a direct link.** Using only the SRAM-tier wiring takes 2.2 + 0.8 for going down and up = 3.0 ns. The 6.11 ns average above uses this value. Direct links are therefore not needed for speed. We would still keep them as a second path, to spread the traffic and to have a spare if one path fails. The shortest routes in this model all use the SRAM tier, so the direct links stay free to take over some traffic. We did not calculate how much that helps.
- **Congestion slows it down.** Cores using the same link at once have to queue. The table above leaves that out, and section J estimates it. Conflicts inside an SRAM bank are not covered in either.
- **Shared data must be kept consistent.** Doing it in hardware adds circuits and traffic. Doing it in software adds work for the compiler.
- **Capacity is about 1.1 GB by our estimate.** It takes the density of AMD's V-Cache [26] and assumes half the area is usable, not counting the shelf for the power columns. The weights of a 70B model (about 71 GB) do not fit.
- **The network produces heat too.** Fortunately, the centre crossing lies under the post, where cooling is best.

In short, the SRAM tier **reduces the delay but does not remove it.**

## B. Two long dies and two small dies

Code: [`layout22.py`](../model/layout22.py), [`variants.py`](../model/variants.py)

![Ring made of two long dies and two small dies](../images/08-variant-2plus2.png)

The same ring is built from two long dies (12), each with three cores in a row, and two small dies (13). We capped the long side at 33 mm, because a lithography tool prints at most 26×33 mm in one exposure [34]. Leaving room for cutting, the long die is **32.8×11 mm (361 mm²)** and the small die 11×11 mm (121 mm²).

### B.1 Die yield

Yield is estimated as e<sup>−defect density × area</sup>. At 0.1 defects per cm², the small die gives e<sup>−0.121</sup> = 88.6% and the long die e<sup>−0.361</sup> = 69.7%.

| Defects per cm² | Small die | Long die | Long die with at least 2 good cores | Silicon used per set (8 small / 2+2 / 2+2 with faulty cores switched off) |
|---|---|---|---|---|
| 0.05 | 94.1% | 83.5% | 99.0% | 1,028 / 1,121 / 986 mm² |
| 0.10 | 88.6% | 69.7% | 96.4% | 1,093 / 1,308 / 1,021 mm² |
| 0.20 | 78.5% | 48.6% | 88.2% | 1,233 / 1,793 / 1,126 mm² |

A larger die has a **lower** yield. One study used a defect density of 0.11 for a 5 nm process [32]. The long die comes out ahead, however, if a faulty core can be switched off and the die sold as a lower grade. AMD, too, enables only 38 of the 40 units on its compute die [35].

### B.2 Assembly yield

The number of attached parts falls from 21 to 17. At 99% each, that is 0.99<sup>21</sup> = 81.0% against 0.99<sup>17</sup> = 84.3%. Bonding a larger area at once can fail more often [33], so using the same 99% for the long die is optimistic.

### B.3 Communication, heat and stress

- **Communication:** die boundaries fall from eight to four. Without the SRAM-tier route, the average delay is 24% shorter (7.31 against 9.60 ns). With it, the gap shrinks to about 7% (5.71 against 6.11 ns).
- **Heat:** almost the same. On the same HBM the peak is 68.4°C, close to the 67.3°C of eight small dies.
- **Warping:** a long, thin die bends more easily, and because materials expand by different amounts, the bonds at its ends carry more stress. We did not calculate this.
- **Power:** a long die has its whole long side on the outer edge, which suits the side feed.
- **Masks:** two kinds of die need two mask sets. Using the small dies for I/O or control would make that cost worthwhile, but two compute cells would be lost.
- **SRAM tier:** the present four pieces still work.
- **Next-generation tools:** High-NA EUV prints only half the area at once (26×16.5 mm), so the long die does not fit [34].

The conclusion is similar at equal size (32.8 mm long, 1 mm gaps between dies). Eight small dies of 113 mm² total 903 mm² with an 89.3% yield, while 2+2 totals 964 mm², or 7% more compute area.

### B.4 Verdict

| Goal | Better layout |
|---|---|
| Die yield, a single mask set, next-generation lithography | 8 small dies |
| A simple design with no network in the SRAM tier | 2+2 |
| Fewer assembly steps, or selling dies with a faulty core as a lower grade | 2+2 |

**The base design stays with eight small dies.** With the SRAM-tier route, the delay advantage of 2+2 is small, and the cost is almost the same (section F).

## C. The edge that sticks out past the cores

Code: [`variants.py`](../model/variants.py), [`power.py`](../model/power.py)

![Water block with a rim reaching down to the ledge](../images/09-ledge-rim.png)

HBM4-class stacks are about 12.8×11 mm [37], wider than a compute die in one direction. Laid out as they are, the lower layers measure about 39.5×35 mm and stick out about 2.2 mm past the cores on two sides. On the other two, the eight small dies are also 35 mm long, so nothing sticks out. The long dies of 2+2 are shorter (32.8 mm), which leaves about 1.1 mm there. We lowered a rim of the water block (14) onto the SRAM there. The HBM runs at 20 W per stack.

| Case | HBM peak | Contact area |
|---|---|---|
| 8 small dies, no rim | 68.8°C | 0 |
| **8 small dies, two wide sides** | **65.1°C** | 140 mm² |
| 2+2, no rim | 69.4°C | 0 |
| 2+2, two wide sides | 66.0°C | 140 mm² |
| 2+2, two narrow sides | 68.8°C | 59 mm² |
| 2+2, all four sides | 64.4°C | 193 mm² |

**The two wide sides help, and the two narrow ones of 2+2 make little difference.** The wide sides alone lower the peak by 3.7°C. Expressed as the memory power allowed at 85°C (with the converter heat of section D.1 included), that is a rise from 35.8 W to 45.0 W per stack, or 26%.

What happens to the voltage drop if power enters only from the other two sides?

| Voltage | From four sides | From two sides |
|---|---|---|
| 0.75 V | 58.7 mV (7.8%) | 142 mV (19.0%) |
| 6 V | 7.34 mV (0.12%) | 17.8 mV (0.30%) |

At 6 V, using only two sides does little harm. The best use is therefore **cooling on the two wide sides and power on the other two**.

**The power sides need a shelf, though.** The columns rise beside the HBM, so the SRAM tier has to reach out past the HBM block, not just past the cores. Allowing 0.5 mm for a gap, 1.2 mm for the column and 0.3 mm for the edge, we need **about 2 mm** on each of the two sides (assumed). The sizes and costs below include it.

- **The converters are better kept off the edge.** Stepping down to 0.75 V there would lose 8 to 19%, as the table shows. The final converters belong right under the cores, and the edge suits high-voltage columns and capacitors. The area needed is about 70 mm²: 700 A divided by 10 A per mm² [36].
- **Other uses:** circuits for external signals, test contacts, and a seal and support for the water block.

## D. HBM generation, and a custom memory

### D.1 Choosing a generation

We put each stack's power at full speed into the model. Unlike the tables in section C, this one also includes the 58 W lost in voltage conversion, placed in the SRAM tier right under the cores. That alone raises the base case at 20 W per stack from 68.8°C to 70.0°C. Power is bandwidth × energy per bit × 8. For HBM4E, 4.0 TB/s × 2.05 pJ × 8 ≈ 66 W.

| Generation | Bandwidth per stack | Energy per bit | Power per stack | HBM peak |
|---|---|---|---|---|
| HBM3E | 1.2 TB/s | 3.44 pJ, sourced [30] | 33 W | 79.5°C |
| HBM4 | 2.0 TB/s | 2.46 pJ, estimated from the maker's ratio [37] | 39 W | 88.3°C |
| HBM4E | 4.0 TB/s | 2.05 pJ, estimated from the maker's ratio [13] | 66 W | 113.2°C |
| HBM5 class | about 4 TB/s | Projection [38] | 100 W | 146.0°C |

HBM3E was calculated on 11×11 mm sites and the others at HBM4 size. We found no published HBM5 standard, so those values are a projection by KAIST.

At the usual DRAM limit of 85°C, each stack can use 35.8 W. For that power, HBM4 delivers 1.82 TB/s and HBM4E 2.19 TB/s. With the rim (45.0 W), HBM4E delivers 2.75 TB/s. These are values from the simple model. With the cooler worked out from its dimensions (section H), the limit is 35.4 W and HBM4E delivers 2.17 TB/s. Section E onwards uses those.

The limit depends on where the converter heat is released. Spread evenly over the whole SRAM tier, it is 33.9 W (2.07 TB/s). In the core layer, it is 36.1 W (2.20 TB/s).

**So we pick HBM4E, held to about 55% of its full speed.** It moves more data for the same heat, and it is also the generation where custom base dies begin [39]. SK hynix has started mass production of an 8-high 32 GB part [13]. Nine of them give 288 GB and about 20 TB/s. **In other words, this structure cannot run the newest HBM at full speed.** That is the biggest weakness in this proposal.

### D.2 Designing a memory from scratch

Standard HBM was designed to sit beside a GPU. If we designed a memory to lie under a compute layer, we would change these things.

- **Make it thin:** 4 to 8 layers instead of 12, about 0.3 mm thick
- **Drop the base die** and move its functions into the SRAM tier
- **Connect upward:** signals leave through hybrid bonds on the top face, not the bottom
- **Cool the edge too:** use the rim from section C

| At 40 W per stack, without converter heat | HBM peak |
|---|---|
| Standard stack | 87.8°C |
| Standard stack + rim | 79.8°C |
| Thin custom memory | 81.1°C |
| **Thin custom memory + rim** | **67.7°C** |
| The same + copper column at the centre | 69.9°C |

With the converter heat included, the power allowed at 85°C roughly doubles, from 35.8 W to 76.8 W. We dropped the copper column because it takes memory space and raised the temperature.

**The drawbacks are large.** There is no standard part to buy, and it would have to be developed with a DRAM maker. Fewer layers mean less capacity. Bad dies are hard to find before stacking, and hot DRAM needs refreshing more often.

**Similar efforts already exist.** Samsung's zHBM stacks DRAM directly on the processor and is described with 1 to 4 layers [40][41]. Micron is reported to be preparing vHBM [42], and SK hynix a 3D HBM that sits on logic [43]. d-Matrix has placed a compute die on custom DRAM [48]. In the first three the DRAM is on top. In MADANG, as at d-Matrix, the logic is on top. We do not claim to be first.

## E. Size

| Part | Base design (8 small dies) | 2+2 |
|---|---|---|
| Compute dies | Eight 11×11 mm, 968 mm² in total | Two 32.8×11 mm + two 11×11 mm, 964 mm² in total |
| SRAM tier | Four pieces of about 19.8×19.5 mm, 1,540 mm² in total | Same |
| HBM4E | Nine of about 12.8×11 mm, 1,267 mm² in total | Same |
| Outline of the stack | About 39.5×39 mm (HBM block 39.5×35 mm + a 2 mm shelf on two sides) | Same |
| Height of the stack (assumed) | About 1.1 mm: HBM 0.775 + SRAM 0.1 + cores 0.15 + bonds 0.06 | Same |
| Substrates (assumed) | Interposer about 50×46 mm, package about 75×75 mm | Same |
| Height with the water block (assumed) | About 10 mm | Same |
| Attached parts | 21 | 17 |

This size assumes core power on two sides. With columns and shelves on all four sides, as in the drawings, the SRAM tier would be about 1,700 mm². The drawings are not to scale, so their shelf looks wider than 2 mm. The temperature model leaves the shelf out.

## F. Cost

Code: [`product.py`](../model/product.py)

This is the **cost of parts and assembly** for one unit. It is not a selling price. It leaves out design, masks, verification, losses in early production, sales and warranty. By the usual area formula, one 300 mm wafer yields 514 small dies, 159 long dies or 148 SRAM pieces before defects. Counting real rectangles on the wafer gives 506, 156 and 150, so the long shape changes little.

| Item (US dollars) | Low | Middle | High |
|---|---|---|---|
| Compute dies | 496 | 580 | 714 |
| SRAM tier | 630 | 835 | 1,332 |
| HBM, 288 GB | 4,723 | 11,520 | 13,824 |
| Bonding and package | 1,100 | 2,000 | 4,000 |
| Water block | 150 | 300 | 600 |
| Power parts, board, test | 480 | 800 | 1,200 |
| Loss from failed assembly | 841 | 3,768 | 11,452 |
| **Total (8 small dies)** | **8,420** | **19,803** | **33,122** |
| Total (2+2) | 8,340 | 19,213 | 31,110 |
| Total (2+2, long dies with one faulty core also used) | 8,263 | 19,017 | 30,519 |

| Input | Low / middle / high | Basis |
|---|---|---|
| One N2 wafer | USD 30,000 / USD 33,000 / USD 36,000 | Low value reported [49], the rest assumed |
| One N5 wafer | USD 16,000 / USD 17,500 / USD 19,000 | Low value reported [49], the rest assumed |
| Defects per cm² | 0.05 / 0.10 / 0.20 | Assumed |
| HBM, per GB | USD 16.4 / USD 40 / USD 48 | Low: HBM4 in 2026. Middle: the floor of the HBM4E outlook (above USD 5 per Gb), both TrendForce [51]. High: assumed |
| Extra cost of through-silicon vias in the SRAM tier | 20% in all three cases | Assumed |
| Success rate per attached part | 99.5 / 99 / 98% | Assumed |
| Bonding, cooling, test | As in the table | Assumed |

- **HBM is most of the cost.** It is about 72% of the parts cost in the middle case. For comparison, one estimate put the production cost of an NVIDIA B200 at about USD 6,400 [53], though at a time when HBM was much cheaper.
- **Failed assembly is expensive.** One bad attachment throws away the costly HBM as well. If the cores and SRAM are bonded and tested before they meet the HBM, the middle case falls to USD 18,408.
- **2+2 costs almost the same.** It looks about 3% cheaper, but with that early test it comes to USD 18,529 and the advantage disappears. If long dies with one faulty core are used too, it is USD 18,334, about the same again. Those units have fewer working cores and would sell as a lower grade.

One-off costs are separate. Designing a 2 nm-class chip from scratch was once estimated at about USD 725 million [52]. A mask set costs about USD 15 million at N3 [50] and should cost more at N2. The 2+2 layout needs one more compute mask set.

## G. Performance and a hypothetical comparison

Code: [`product.py`](../model/product.py)

### G.1 How we estimated it

- **Power:** cores 480 W + SRAM 45 W + conversion loss 58 W + external links and margin 100 W (assumed) + HBM 319 W (35.4 W × 9) = **1,002 W**. The 35.4 W limit includes the heat of the conversion loss. The external links are assumed to sit outside the stack, so their 100 W is not in the temperature model. Placing them inside the stack would lower the limit further.
- **Compute:** we took the compute per watt of non-memory power from public products, in 8-bit floating point (FP8): 5.1 TFLOPS/W for B200, 9.4 for Rubin and 9.9 for MI455X. The mean of the last two, times our power, gives **6.6 PFLOPS**. At B200's level it would be only 3.5 PFLOPS.
- **Bandwidth:** 2.17 TB/s × 9 = **19.5 TB/s**. Depending on where the converters sit, it ranges from 18.6 to 19.8 TB/s.

### G.2 The numbers side by side

These are public specifications checked on 27 December 2026. **Only our row is a paper estimate. The others are maximum values stated by the makers.** The two are not equally reliable. The B200 row is the version that draws up to 1,200 W. On the HGX B200 board, NVIDIA lists 4.5 PF per GPU [44]. The Rubin row uses NVIDIA's per-GPU figures. The system total for HGX Rubin NVL8 on the same page works out to about 16.3 PF and 16.3 TB/s per GPU.

| | Memory | Bandwidth | FP8 compute | Power | Bytes per 1,000 operations |
|---|---|---|---|---|---|
| **MADANG (paper estimate)** | 288 GB | 19.5 TB/s | 6.6 PF | 1,002 W | 2.97 |
| NVIDIA B200, 1,200 W version [45] | 192 GB | 8.0 TB/s | 5.0 PF | 1,200 W | 1.60 |
| NVIDIA Rubin [44] | 288 GB | 22.0 TB/s | 17.5 PF | 2,300 W (reported by an analyst site [46]) | 1.26 |
| AMD MI455X [47] | 432 GB | 23.3 TB/s | 20.1 PF | 2,500 W | 1.16 |

| Scaled to 1 kW | Bandwidth | FP8 compute |
|---|---|---|
| **MADANG (paper estimate)** | 19.5 TB/s | 6.6 PF |
| B200 | 6.7 TB/s | 4.2 PF |
| Rubin | 9.6 TB/s | 7.6 PF |
| MI455X | 9.3 TB/s | 8.1 PF |

We also wanted to compare by compute area, but the exact areas of Rubin and MI455X are not public. If Rubin's two dies fill the exposure limit (858 mm² × 2), it reaches 10.2 TFLOPS per mm², against 6.8 for MADANG's 968 mm². The limit on MADANG is power, not area.

### G.3 Running a language model

Take Llama 3.1 70B in 8 bits [54]. The weights are 70.6 GB, and the KV cache (the memory of the conversation) for one token is 2 × 80 layers × 8 × 128 = 163,840 bytes. One user with 4,096 tokens needs 0.67 GB. We assumed **the same for every chip**: 70% of peak bandwidth and 50% of peak compute.

The time for one step is **whichever is longer, reading the memory or computing**. For MADANG with 64 users at once:

- Data to read: 70.6 + 64 × 0.67 ≈ 113.5 GB. At 70% of 19.5 TB/s, that takes 8.3 ms
- Computing: 64 × 2 × 70.6 billion ≈ 9.0 trillion operations. At 50% of 6.6 PFLOPS, that takes 2.8 ms
- The longer one is 8.3 ms, and 64 tokens come out in that time, so about 7,700 tokens per second. With the converter heat spread over the whole SRAM tier, it is about 7,350

| Tokens per second | 1 user, generating | 64 users, generating | 64 users, per kW | Prompt processing | Prompt processing, per kW |
|---|---|---|---|---|---|
| **MADANG (paper estimate)** | 191 | 7,691 | 7,679 | 23,259 | 23,222 |
| B200 | 79 | 3,156 | 2,630 | 17,705 | 14,754 |
| Rubin | 216 | 8,680 | 3,774 | 61,969 | 26,943 |
| MI455X | 229 | 9,193 | 3,677 | 71,282 | 28,513 |

The other chips' figures are not measurements either. They are public specifications put into the same formula.

### G.4 Where MADANG falls short

- **Total compute is about a third of the newest chips.** In processing long prompts, MADANG is behind Rubin and MI455X both in total and per kilowatt.
- **The lead in generation per kilowatt is not a proven advantage.** Our power is a paper estimate, while theirs is a maximum that includes chip-to-chip links and margin.
- **The compute figure is borrowed.** It assumes that MADANG's cores would be as efficient as those of finished products. No core has been designed, so 6.6 PFLOPS is a target rather than a result.
- **There is no thermal margin.** These figures have the HBM at exactly 85°C. Adding margin would cut bandwidth first.
- **There is no software and no validation.** In real products, these make a large difference to performance.

The use that suits this structure is therefore not training or long prompts, but **token generation, where bandwidth matters most**.

## H. Water flow

Code: [`water.py`](../model/water.py)

The temperature model uses one number for cooling, 200,000 W/m²K, and treats the water as 40°C everywhere. Here we check whether water can really do that. We assumed channels 0.05 mm wide and 0.3 mm deep with 0.05 mm walls between them, over a 36×36 mm plate, and smooth (laminar) flow. The program solves the flow in the channel cross-section itself. For square and 1:2 channels, it matches textbook friction values [55].

**The cooling number is reachable on paper.** These channels give about 258,000 W/m²K, above the 200,000 we used.

**The path must be short.** At 5 litres per minute, the pressure depends mostly on how far the water travels in the narrow channel.

| How the plate is divided | Water speed | Pressure loss | Pumping power |
|---|---|---|---|
| One pass, 36 mm | 15.4 m/s | 2,121 kPa | 177 W |
| 3 zones, 12 mm each | 5.1 m/s | 236 kPa | 19.6 W |
| **6 zones, 6 mm each** | **2.6 m/s** | **59 kPa** | **4.9 W** |
| 12 zones, 3 mm each | 1.3 m/s | 15 kPa | 1.2 W |

One pass is impossible in practice. Six zones or more are reasonable, and the 2007 cooler [1] was built the same way, with a flow path of about 3 mm. The water block therefore needs a layer that distributes water to many short zones. The drawings of the base design do not show it; its dimensions are set in the [text on the improved version](madang-improved.en.md).

**The water warms up.** At 5 litres per minute, 705 W warms it by 2.0°C, and the roughly 900 W at the 85°C limit warms it by about 2.6°C. We first took the outlet temperature for the whole plate, a cautious rule, and wrote that HBM speed falls by about 8%. With the channel dimensions fixed and the warming solved along the way, the loss is about 1%: the limit is 35.4 W per stack, and HBM4E delivers 2.17 TB/s. The temperature of the incoming water matters far more. The 40°C in this text is the **water entering the chip**. If the building's facility water is at 40°C (ASHRAE W40), about 45°C reaches the chip after the heat exchanger, and the nine stacks together fall to 16.7 TB/s. Sections 4 to 6 of the [text on the improved version](madang-improved.en.md) give the full calculation.

**Not included:** pressure loss in the distribution layer, uneven flow between channels, clogging, and the flow inside the centre post.

## I. Power columns

Code: [`columns.py`](../model/columns.py)

Section C counted only the loss inside the SRAM tier. Here we add the columns, their solder joints and the shelf. The load is 583 W: 480 W for the cores, 45 W for the SRAM and 58 W of conversion loss. That is 97 A at 6 V. We assumed copper columns 1.2 mm square and 0.85 mm tall with SAC305 solder at both ends [56], and that the current comes back through as many columns as it goes in.

| | Columns on four sides (52) | Columns on two sides (26) |
|---|---|---|
| Current per column | 3.7 A | 7.5 A |
| Current density | 2.6 A/mm² | 5.2 A/mm² |
| Loss in columns and solder | 0.14 mV | 0.29 mV |
| Loss in the shelf | 1.9 mV | 3.7 mV |
| Loss in the SRAM tier | 8.9 mV | 21.6 mV |
| **Total, there and back** | **10.9 mV (0.18%)** | **25.6 mV (0.43%)** |

**The columns are not the bottleneck.** Almost all of the loss is in the thin wiring of the tier. **We also corrected an error here.** An earlier version gave 1.7 A and 3.4 A per column. It left out the conversion loss and treated every column as carrying current in the same direction.

**Not included:** contact resistance beyond the solder, uneven sharing between columns, fast changes in current, and the last step down under the cores.

## J. Network traffic

Code: [`congestion.py`](../model/congestion.py)

The delays in section A assume an empty network. Here every core sends data to random other cores, and packets queue at each link. We assumed that each boundary between cells carries 2 TB/s in each direction, about the speed of one HBM stack here, and that packets are 256 bytes. We used a standard queueing formula and checked it by simulating 150,000 packets. The two differed by at most about 5%.

| How full the busiest link is | Ring only | With the SRAM-tier route |
|---|---|---|
| Nearly empty | 9.6 ns | 6.1 ns |
| 50% | 9.7 ns | 6.3 ns |
| 80% | 10.2 ns | 6.7 ns |
| 95% | 12.4 ns | 8.3 ns |
| **Traffic per core when a link fills up** | **1.75 TB/s** | **2.67 TB/s** |

**The SRAM-tier route also carries about half as much traffic again.** The benefit is therefore not only shorter delay.

**The centre is a busy spot, though.** No core sits above the centre HBM, so all of its data has to travel sideways through the SRAM tier. That alone takes up 27% of the links around the centre and lowers the limit from 2.67 to 2.27 TB/s per core.

**Data placement matters.** Summing partial results is light: for 64 users we estimate about 20 GB/s per core. Copying everything from all nine HBM stacks to all eight cores is impossible, because 19.5 TB/s would have to reach each core. Each core should work mostly on data from the HBM below it.

**Not included:** conflicts inside SRAM banks, bursts, limited buffers and protocol overhead. A real network fills up earlier.

## K. Prior work

We looked for each element and for the combination on 27 December 2026, using web search, Google Patents, Justia, arXiv and ResearchGate, mostly in English. We opened the sources below ourselves. **This is a list of similar work, not a legal opinion**, and it does not say whether anything can be patented or used freely.

| Prior work | What is close | What differs in MADANG |
|---|---|---|
| IBM patent US 7,928,562 (filed 2008) [57] | **Closest to the T block.** The upper dies are split to leave a gap, and part of the lid reaches through it to touch the die below | A ring of eight cores, water channels in the block, SRAM and HBM below |
| Google patent US 11,158,566 (filed 2019) [58] | **Closest to the ring.** The compute parts of a chip form a ring around a cooler centre, under a liquid-cooled plate | The centre is an opening the cooler goes down through. In the Google patent the plate stays on top |
| Georgia Tech and SK hynix, 2025 [59] | **Closest to the power feed.** Logic on HBM, 6 V supply, step-down near the logic | Power comes from the sides, not up through the memory |
| Kepler Computing patent US 11,152,343 (filed 2019) [60] | A compute die on memory dies, with a cooler on top. The die between them can be a cache | Ring, centre cooling and side power |
| AMD application US 2025/0157987 (filed 2023) [61] | A cooler on logic, logic on DRAM | Power there comes up through the memory, and there is no SRAM die |
| Intel patent US 8,547,769 [62] | A higher voltage sent through a 3D stack and stepped down on each layer | Power from the sides |
| Application US 2024/0162192 [63] | Cache and voltage converters in the die under the cores | HBM below, ring and centre cooling |
| Tesla application EP 4305937 [64] | A cooling plate with sliding feet that absorb height differences between chips. It may help with our two-height contact problem | Not a stacked structure like ours |
| UCLA thesis, 2026 [65] | Finds that a GPU on HBM is limited mainly by power delivery, and HBM on a GPU mainly by heat | An analysis, not this structure |
| Tri-Stack-PIM [66], LaMoSys3.5D [67], ThAME [68] | Recent studies of stacked logic and memory | None has an SRAM die between logic and memory |

**In short, each idea has something close, and some are more than 15 years old.** We did not find one source that combines the ring, the cooler through its centre, the SRAM tier, HBM below and side power. That does not prove there is none.

**What we could not check.** We read only the abstract and roughly the first fifth of the long Google patent. We could not open US 7,592,697 (Intel), US 2023/0095063 on power planes on top of stacked dies, US 2025/0220925 on 3D memory with hybrid bonding, or WO 2013/074484 (Micron). One Google Patents search returned about 1,150 results, and we looked only at the first page. Korean, Chinese and Japanese patents were hardly covered.

## Sources

Numbers 1 to 23 are in the [long version](madang-long.en.md#sources).

24. INTACT, [a 96-core processor with six chiplets on an active interposer](https://scispace.com/pdf/intact-a-96-core-processor-with-six-chiplets-3d-stacked-on-hllhck4f45.pdf)
25. SNIA SDC 2022. [Universal Chiplet Interconnect Express](https://www.snia.org/sites/default/files/2025-05/SNIA-SDC22-Sharma-Universal-Chiplet-Interconnect-Express.pdf)
26. WikiChip Fuse. [AMD 3D V-Cache](https://fuse.wikichip.org/?p=5531)
27. B. Dally (2023). [Energy-efficient AI hardware, keynote slides](https://aha.stanford.edu/sites/g/files/sbiybj20066/files/media/file/aha-retreat-2023_dally_keynote_en_eff_ai_hw_0.pdf)
28. Chips and Cheese (2024). [Telum II at Hot Chips 2024](https://chipsandcheese.com/p/telum-ii-at-hot-chips-2024-mainframe-with-a-unique-caching-strategy)
29. [GH200 memory measurements, arXiv 2408.11556](https://arxiv.org/abs/2408.11556)
30. [HBM3E energy per bit, arXiv 2602.18568](https://arxiv.org/abs/2602.18568)
31. [3DLS, arXiv 2607.01617](https://arxiv.org/abs/2607.01617)
32. [Chiplet Actuary, arXiv 2203.12268](https://arxiv.org/abs/2203.12268)
33. [YAP+, arXiv 2511.05506](https://arxiv.org/abs/2511.05506)
34. Bits&Chips. [Exposure fields and bigger EUV masks](https://bits-chips.com/article/asml-throws-weight-behind-bigger-euv-masks/)
35. AMD. [CDNA 3 white paper](https://www.amd.com/content/dam/amd/en/documents/instinct-tech-docs/white-papers/amd-cdna-3-white-paper.pdf)
36. Intel (2026-08). [Foundry power delivery white paper](https://www.intel.com/content/dam/www/central-libraries/us/en/documents/2026-08/foundry-power-delivery-white-paper.pdf)
37. ServeTheHome (2026). [SK hynix HBM packaging at Hot Chips 2026](https://www.servethehome.com/sk-hynix-hbm-packaging-at-hot-chips-2026/)
38. Tom's Hardware. [KAIST HBM roadmap](https://www.tomshardware.com/tech-industry/hbm-development-roadmap-revealed-hbm8-with-a-16-384-bit-interface-and-embedded-nand-in-2038)
39. TechTimes (2026-10-22). [Micron HBM roadmap](https://www.techtimes.com/articles/329350/20261022/micron-maps-annual-hbm-advances-2030-rejects-chinese-density-workaround.htm)
40. Tom's Hardware (2026). [Samsung three-phase HBM roadmap](https://www.tomshardware.com/tech-industry/semiconductors/hot-chips-2026-samsung-reveals-a-three-phase-hbm-roadmap-that-puts-logic-and-compute-inside-memory-zhbm-ultimately-stacks-dram-directly-on-top-of-the-processor)
41. M. Lapedus. [Samsung zHBM](https://marklapedus.substack.com/p/samsung-debuts-new-3d-hbm-flash-memory)
42. The World Model. [Micron vertical HBM](https://theworldmodel.substack.com/p/micron-vertical-hbm-memory-on-logic)
43. KED Global (2025-04-18). [SK hynix 3D HBM](https://www.kedglobal.com/korean-chipmakers/newsView/ked202504180004)
44. NVIDIA. [HGX platform specifications](https://www.nvidia.com/en-us/data-center/hgx/)
45. NVIDIA. [Inside Blackwell Ultra](https://developer.nvidia.com/blog/inside-nvidia-blackwell-ultra-the-chip-powering-the-ai-factory-era)
46. SemiAnalysis. [Vera Rubin co-design](https://newsletter.semianalysis.com/p/vera-rubin-extreme-co-design-an-evolution)
47. AMD. [Instinct MI455X](https://www.amd.com/en/products/accelerators/instinct/mi400/mi455x.html), [Helios datasheet](https://www.amd.com/content/dam/amd/en/documents/products/accelerators/instinct/amd-instinct-helios-mi455x.pdf)
48. ServeTheHome (2026). [d-Matrix Raptor at Hot Chips 2026](https://www.servethehome.com/d-matrix-raptor-3d-dram-accelerator-for-generative-inference-at-hot-chips-2026/?type=Event)
49. Tom's Hardware. [Reported TSMC wafer prices](https://www.tomshardware.com/tech-industry/semiconductors/tsmc-could-charge-up-to-usd45-000-for-1-6nm-wafers-rumors-allege-a-50-percent-increase-in-pricing-over-prior-gen-wafers)
50. Silicon Analysts. [N3 cost guide](https://siliconanalysts.com/guide/tsmc-3nm-cost)
51. TechTimes (2026-11-18), citing TrendForce. [HBM4 price forecast](https://www.techtimes.com/articles/331031/20261118/hbm4-memory-price-forecast-trendforce-sees-3-550-per-gigabit-next-year-205-now.htm)
52. Tom's Hardware, citing IBS. [2 nm chip design cost](https://www.tomshardware.com/news/firm-estimates-a-2nm-chip-now-costs-dollar725-million-to-design)
53. Epoch AI. [B200 cost breakdown](https://epoch.ai/data-insights/b200-cost-breakdown)
54. [The Llama 3 Herd of Models, arXiv 2407.21783](https://arxiv.org/abs/2407.21783)
55. Memorial University of Newfoundland. [Laminar flow friction and heat transfer in non-circular ducts](https://research.library.mun.ca/2485/3/Laminar_Flow_Friction_and_Heat_Transfer_in_Non-.pdf)
56. Indium Corporation. [SAC305 product data sheet](https://www.indium.com/wp-content/uploads/2025/03/Indalloy256-for-Preforms-PDS-100346-R0-1.pdf)
57. IBM. [US 7,928,562 B2, segmentation of a die stack for 3D packaging thermal management](https://patents.google.com/patent/US7928562)
58. Google. [US 2020/0373222 A1, granted as US 11,158,566 B2](https://patents.google.com/patent/US20200373222A1/en)
59. Georgia Tech and SK hynix (2025). [3D stacked HBM and compute accelerators for LLM](https://www.researchgate.net/publication/396191951_3D_Stacked_HBM_and_Compute_Accelerators_for_LLM_Optimizing_Thermal_Management_and_Power_Delivery_Efficiency)
60. Kepler Computing. [US 11,152,343](https://patents.justia.com/patent/11152343)
61. AMD. [US 2025/0157987 A1](https://patents.google.com/patent/US20250157987A1/en)
62. Intel. [US 8,547,769 B2](https://patents.google.com/patent/US8547769)
63. [US 2024/0162192 A1](https://patents.justia.com/patent/20240162192)
64. Tesla. [EP 4305937 A1](https://patents.google.com/patent/EP4305937A1)
65. C. Lee (2026). [A modeling framework for architecture-level exploration of high-bandwidth memory systems, UCLA thesis](https://escholarship.org/content/qt4q14k7xf/qt4q14k7xf.pdf)
66. [Tri-Stack-PIM, arXiv 2611.13644](https://arxiv.org/abs/2611.13644)
67. [LaMoSys3.5D, arXiv 2512.08731](https://arxiv.org/abs/2512.08731)
68. [ThAME, arXiv 2607.17074](https://arxiv.org/abs/2607.17074)

## Licence

Text, images and model code are under [CC BY-NC 4.0](../LICENSE).
