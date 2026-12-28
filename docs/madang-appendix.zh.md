# MADANG 附录：通信、布局、存储器、成本、性能

[长文](madang-long.zh.md) | [English](madang-appendix.en.md) | **中文** | [한국어](madang-appendix.ko.md) | [日本語](madang-appendix.ja.md)

这里详细列出长文中只简单提到的计算。**全部是纸面估算**，不是真实芯片或精细仿真的结果。表中的“来源”是取自公开资料的值，“假设”是我们自己定的值。来源 1 至 23 号见[长文](madang-long.zh.md#来源)，24 号起见本文末尾。

## A. 核心之间的通信

计算代码：[`noc.py`](../model/noc.py)

![核心之间的两条通路](../images/07-core-routes.png)

A（红色）是沿圆环绕行的通路，B（蓝色）是在 SRAM 层里从柱子下方穿过的通路。

### A.1 距离

| 布局 | 平均格数 |
|---|---|
| 填满的 3×3，9 个核心 | 72 ÷ 36 = 2.00 |
| 圆环，8 个核心 | 64 ÷ 28 = 2.29 |
| 圆环 + 从柱子下方穿过的通路 | 60 ÷ 28 = 2.14 |

只看格数，收益不大。更大的差别在于**要跨过几次芯片边界**。沿圆环走，每一格都要换芯片，而在同一块 SRAM 里不用换。

### A.2 输入值

| 项目 | 延迟 | 能量 | 依据 |
|---|---|---|---|
| 芯片内连线 | 每 1mm 0.10ns | 每 1mm 0.10pJ/bit | 延迟为假设，能量有来源[27] |
| 一个路由电路 | 1.0ns | 未计入 | 假设 |
| 跨过芯片边界 | 2.0ns | 0.25pJ/bit | 来源[25]的目标值 |
| 上下移动一层 | 0.4ns | 0.05pJ/bit | 我们根据[20][26]估算 |
| 读取 SRAM | 3.6ns | 1.6pJ/bit | 延迟有来源[28]，能量由[27]换算 |
| 读取 HBM | 344ns | 3.44pJ/bit | 来源[29][30]，从 GPU 测得的完整路径 |

### A.3 手算示例

一格是 12mm，连线 1.2ns 加上路由 1.0ns，等于 **2.2ns**。

- **直接到相邻核心：** 2.2 + 边界 2.0 = 4.2ns
- **沿圆环到对面：** 4 格 × 4.2 = 16.8ns
- **从柱子下方到对面：** 2 格 × 2.2 + 上下 0.8 + 中心处跨块 2.0 = 7.2ns

中心上方没有核心可以把四块 SRAM 连起来，所以块与块之间要另设直接连接，上面的 2.0ns 就是这部分。

### A.4 结果

| 布局 | SRAM 层通道 | 平均 | 最差 | 平均能量 |
|---|---|---|---|---|
| 8 个小芯片 | 无 | 9.60ns | 16.8ns | 3.31pJ/bit |
| **8 个小芯片** | **有** | **6.11ns** | **11.2ns** | **2.75pJ/bit** |
| 2 长 + 2 小 | 无 | 7.31ns | 12.8ns | 3.03pJ/bit |
| 2 长 + 2 小 | 有 | 5.71ns | 10.4ns | 2.70pJ/bit |

这是没有拥堵时单个信号所需的时间，实际产品会更慢。例如，在芯粒下层布置通信网络的研究芯片 INTACT，到相邻芯粒需要 7.2ns，跨过 25mm 需要 15.2ns[24]。因此，这些数字更适合用来看**相对差别**，而不是绝对值。

### A.5 通路变短，访问次数也变少

SRAM 层有两种不同的作用。

1. **通路变短。** 上面的表说的就是这一点。
2. **减少访问 HBM 的次数。** 8 个核心使用同一份数据时，从 HBM 读八次，每 1 比特要 27.5pJ。读一次放进 SRAM 再分发，则是 15.4pJ，约减少 44%。等待时间也从 344ns 变成几纳秒到十几纳秒。

| 任务 | 效果 |
|---|---|
| 向多个核心分发相同的权重 | 大。读一次，再分发 |
| 把各核心的部分结果相加（all-reduce） | 大。大语言模型每个 token、每一层都要做两次[31] |
| 多个核心一起读 KV 缓存 | 有，但仅限 SRAM 放得下的部分 |
| 各核心从 HBM 连续读取不同的数据 | 几乎没有。由 HBM 带宽决定 |
| 相邻核心之间的小信号 | 只经过 SRAM 层的布线时略有好处，存入 SRAM 再读出则更慢，见下文 |

### A.6 局限

- **访问 SRAM 也需要时间。** 发给相邻核心时，直接连接是 4.2ns，写入 SRAM 再读出是 10.2ns。
- **只经过而不存储时，比直接连接更快。** 只用 SRAM 层的布线时，2.2 + 上下各一次共 0.8 = 3.0ns。上面的平均值 6.11ns 就是用这个值算出的。所以从速度上看并不需要直接连接。不过我们仍倾向于保留它，用来分担通信量，并在一条路径出故障时作为备用。在这个模型里，最短路径都经过 SRAM 层，所以空闲的直接连接可以分担一部分通信量。能改善多少，我们没有计算。
- **拥堵时会变慢。** 多个核心同时使用同一条链路时要排队。上表没有包含这一点，J 节另外作了估算。SRAM 区域内部的冲突在两处都没有计入。
- **数据要保持一致。** 用硬件实现，电路和信号会增加；用软件实现，编译器的工作会增加。
- **容量估算约为 1.1GB。** 这是按 AMD V-Cache 的密度[26]，并假设只有一半面积可用得出的，不含供电柱所在的平台。70B 模型的权重（约 71GB）放不下。
- **通信网络也会发热。** 好在中心通道位于冷却最好的柱子下方。

总之，SRAM 层**能减少延迟，但不能消除延迟。**

## B. 2 个长芯片和 2 个小芯片

计算代码：[`layout22.py`](../model/layout22.py)、[`variants.py`](../model/variants.py)

![2 个长芯片和 2 个小芯片拼成的圆环](../images/08-variant-2plus2.png)

用 2 个长芯片（12，每个有排成一列的 3 个核心）和 2 个小芯片（13）拼成同样的圆环。长边上限定为 33mm，因为光刻机单次曝光的面积是 26×33mm[34]。留出切割余量后，长芯片按 **32.8×11mm（361mm²）**、小芯片按 11×11mm（121mm²）计算。

### B.1 芯片良率

良率用 e<sup>−缺陷密度 × 面积</sup> 估算。如果每 1cm² 有 0.1 个缺陷，小芯片为 e<sup>−0.121</sup> = 88.6%，长芯片为 e<sup>−0.361</sup> = 69.7%。

| 缺陷（每 1cm²） | 小芯片 | 长芯片 | 长芯片至少 2 个核心正常 | 一套所需的硅（8 个 / 2+2 / 2+2 且可关掉坏核心） |
|---|---|---|---|---|
| 0.05 | 94.1% | 83.5% | 99.0% | 1,028 / 1,121 / 986mm² |
| 0.10 | 88.6% | 69.7% | 96.4% | 1,093 / 1,308 / 1,021mm² |
| 0.20 | 78.5% | 48.6% | 88.2% | 1,233 / 1,793 / 1,126mm² |

芯片越大，良率**越低**。有研究对 5nm 工艺使用了 0.11 的缺陷密度[32]。不过，如果长芯片中有一个坏核心时可以关掉它，作为低一档的产品使用，顺序就会反过来。AMD 的计算芯片也只启用 40 个单元中的 38 个[35]。

### B.2 组装良率

要接合的部件从 21 个减少到 17 个。每个按 99% 计算，分别是 0.99<sup>21</sup> = 81.0% 和 0.99<sup>17</sup> = 84.3%。不过一次接合的面积越大，失败也可能越多[33]，所以给长芯片同样的 99% 是偏乐观的假设。

### B.3 通信、热和应力

- **通信：** 芯片边界从 8 处减少到 4 处。没有 SRAM 层通道时，平均延迟短 24%（从 9.60ns 到 7.31ns）。有通道时，差距缩小到约 7%（从 6.11ns 到 5.71ns）。
- **热：** 几乎一样。在相同的 HBM 上，最高温度是 68.4°C，与 8 个小芯片的 67.3°C 相近。
- **翘曲：** 又长又薄的芯片更容易弯曲，而且各种材料的膨胀程度不同，两端的接合处受力更大。这一点没有计算。
- **供电：** 长芯片的整条长边都挨着外侧，很适合侧面供电。
- **掩模：** 芯片有两种，掩模也要两套。如果把小芯片改作输入输出或控制之用，这笔费用就更值得，但会失去两格计算面积。
- **SRAM 层：** 现在的四块可以照用。
- **下一代设备：** High-NA EUV 单次曝光的面积只有一半（26×16.5mm），放不下长芯片[34]。

把尺寸调成完全相同（长 32.8mm，芯片间距 1mm），结论也相近。8 个小芯片每个 113mm²，合计 903mm²，良率 89.3%，而 2+2 合计 964mm²，计算面积多 7%。

### B.4 判断

| 目标 | 合适的布局 |
|---|---|
| 芯片良率、只用一套掩模、下一代光刻机 | 8 个小芯片 |
| SRAM 层里不设通信网络的简单设计 | 2+2 |
| 减少组装步骤，或关掉坏核心作为低一档产品出售 | 2+2 |

**基本方案仍用 8 个小芯片。** 因为有了 SRAM 层通道，2+2 的延迟优势变小，成本也几乎相同（见 F 节）。

## C. 伸出核心之外的边缘

计算代码：[`variants.py`](../model/variants.py)、[`power.py`](../model/power.py)

![向下伸到边缘的水冷块](../images/09-ledge-rim.png)

HBM4 级堆叠约为 12.8×11mm[37]，有一个方向比计算芯片宽。直接排开时，下层约为 39.5×35mm，在两条边上伸出核心约 2.2mm。另外两条边上，8 个小芯片排开也是 35mm 长，所以没有伸出的部分。2+2 的长芯片稍短（32.8mm），那两条边上会留出约 1.1mm。我们让水冷块的边框（14）向下接触这里的 SRAM。HBM 为每个堆叠 20W。

| 情况 | HBM 最高 | 接触面积 |
|---|---|---|
| 8 个小芯片，无边框 | 68.8°C | 0 |
| **8 个小芯片，较宽的两边** | **65.1°C** | 140mm² |
| 2+2，无边框 | 69.4°C | 0 |
| 2+2，较宽的两边 | 66.0°C | 140mm² |
| 2+2，较窄的两边 | 68.8°C | 59mm² |
| 2+2，四条边 | 64.4°C | 193mm² |

**较宽的两边有用，2+2 较窄的两边几乎没用。** 仅较宽的两边就降低 3.7°C。换算成 85°C 以内可用的存储功率（像 D.1 节那样计入转换器的热量），就是每个堆叠从 35.8W 增加到 45.0W，多 26%。

如果只从另外两边供电，压降会怎样？

| 电压 | 从四边 | 从两边 |
|---|---|---|
| 0.75V | 58.7mV（7.8%） | 142mV（19.0%） |
| 6V | 7.34mV（0.12%） | 17.8mV（0.30%） |

用 6V 接收，只用两边也没有大问题。因此最好的用法是**较宽的两边用于冷却，另外两边用于供电**。

**不过，供电的两条边需要平台。** 柱子从 HBM 旁边升起，所以 SRAM 层不仅要伸出核心，还要伸出 HBM 区域。按间隙 0.5mm、柱子 1.2mm、边缘余量 0.3mm 计算，每条边需要**约 2mm**（假设）。下面的尺寸和成本已包含这个平台。

- **转换器最好不要放在边缘。** 在那里降到 0.75V，会像上表那样损失 8 至 19%。最后一级转换器应放在核心正下方，边缘放高电压柱子和电容器。所需面积是 700A 除以每 1mm² 10A[36]，约 70mm²。
- **其他用途：** 外部信号电路、测试触点、水冷块的密封和支撑。

## D. HBM 世代和专用存储器

### D.1 选择世代

我们把每个堆叠全速运行时的功率放进模型。与 C 节的表不同，这里还计入了电压转换损失的 58W 热量，位置是核心正下方的 SRAM 层。仅这部分热量就使每个堆叠 20W 的基本方案从 68.8°C 升到 70.0°C。功率 = 带宽 × 每 1 比特能量 × 8。以 HBM4E 为例，4.0TB/s × 2.05pJ × 8 ≈ 66W。

| 世代 | 每个堆叠的带宽 | 每 1 比特能量 | 每个堆叠的功率 | HBM 最高 |
|---|---|---|---|---|
| HBM3E | 1.2TB/s | 3.44pJ，来源[30] | 33W | 79.5°C |
| HBM4 | 2.0TB/s | 2.46pJ，按厂商公布的比例估算[37] | 39W | 88.3°C |
| HBM4E | 4.0TB/s | 2.05pJ，按厂商公布的比例估算[13] | 66W | 113.2°C |
| HBM5 级 | 约 4TB/s | 预测值[38] | 100W | 146.0°C |

HBM3E 按 11×11mm 的位置计算，其余按 HBM4 的尺寸计算。我们没有找到已公开的 HBM5 标准，表中的值是 KAIST 的预测。

按 DRAM 通常的上限 85°C，每个堆叠可用 35.8W。同样的功率下，HBM4 达到 1.82TB/s，HBM4E 达到 2.19TB/s。连边缘也冷却时（45.0W），HBM4E 为 2.75TB/s。这是简易模型的值。按尺寸逐项计算冷却块后（见 H 节），上限为 35.4W，HBM4E 为 2.17TB/s，从 E 节起使用这组数值。

这个上限取决于转换器的热量在哪里产生。均匀分布在整个 SRAM 层时为 33.9W（2.07TB/s），产生在核心层时为 36.1W（2.20TB/s）。

**所以我们选 HBM4E，但只用到全速的约 55%。** 同样的热量能传送更多数据，而且定制基础芯片也从这一代开始[39]。SK 海力士已开始量产 8 层 32GB 产品[13]。9 个就是 288GB、约 20TB/s。**反过来说，这个结构不能让最新的 HBM 全速运行。** 这是本提案最大的弱点。

### D.2 如果从头设计

标准 HBM 是为放在 GPU 旁边而设计的。如果要重新设计一种铺在计算层下面的存储器，我们会这样改。

- **做薄：** 用 4 至 8 层代替 12 层，厚约 0.3mm
- **去掉基础芯片**，把它的功能移到 SRAM 层
- **向上连接：** 信号不从底面，而是从顶面的混合键合出去
- **边缘也冷却：** 同时使用 C 节的边框

| 每个堆叠 40W 时（不含转换器的热量） | HBM 最高 |
|---|---|
| 标准堆叠 | 87.8°C |
| 标准堆叠 + 边框 | 79.8°C |
| 薄型专用存储器 | 81.1°C |
| **薄型专用存储器 + 边框** | **67.7°C** |
| 上述配置 + 中心铜柱 | 69.9°C |

计入转换器的热量后，85°C 以内可用的功率从 35.8W 增加到 76.8W，约为两倍。在中心插入铜柱的方案只会占用存储空间，温度反而更高，所以去掉了。

**代价很大。** 没有现成的标准产品可买，需要与 DRAM 厂商共同开发。层数减少，容量也会减少。堆叠之前很难筛出不良芯片，温度高时 DRAM 还要更频繁地刷新。

**类似的尝试已经存在。** 三星的 zHBM 把 DRAM 直接叠在处理器上，提到的层数是 1 至 4 层[40][41]。据报道，美光在准备 vHBM[42]，SK 海力士也在准备叠在逻辑芯片上的 3D HBM[43]。d-Matrix 把计算芯片放在专用 DRAM 上[48]。前三者是 DRAM 在上，MADANG 与 d-Matrix 一样是逻辑在上。我们不主张自己是第一个。

## E. 尺寸

| 部件 | 基本方案（8 个小芯片） | 2+2 |
|---|---|---|
| 计算芯片 | 11×11mm 8 个，合计 968mm² | 32.8×11mm 2 个 + 11×11mm 2 个，合计 964mm² |
| SRAM 层 | 约 19.8×19.5mm 4 块，合计 1,540mm² | 相同 |
| HBM4E | 约 12.8×11mm 9 个，合计 1,267mm² | 相同 |
| 整个堆叠的外形 | 约 39.5×39mm（HBM 区域 39.5×35mm + 两条边各 2mm 平台） | 相同 |
| 堆叠高度（假设） | 约 1.1mm：HBM 0.775 + SRAM 0.1 + 核心 0.15 + 接合层 0.06 | 相同 |
| 下方基板（假设） | 中介层约 50×46mm，封装约 75×75mm | 相同 |
| 含水冷块的高度（假设） | 约 10mm | 相同 |
| 要接合的部件 | 21 个 | 17 个 |

这个尺寸假设核心的电力从两条边送入。如果像图中那样在四条边都设柱子和平台，SRAM 层约为 1,700mm²。图不按实际比例绘制，所以平台看上去比 2mm 宽。温度模型没有包含平台。

## F. 成本

计算代码：[`product.py`](../model/product.py)

这是制造一个所需的**部件和组装成本**。它不是售价，也不含设计费、掩模费、验证费、量产初期的损失、销售费和保修费。按常用的面积公式，一片 300mm 晶圆可切出 514 个小芯片、159 个长芯片或 148 块 SRAM（未扣除坏片）。把矩形实际排在晶圆上来数，则是 506、156 和 150，所以长条形状影响很小。

| 项目（美元） | 低 | 中 | 高 |
|---|---|---|---|
| 计算芯片 | 496 | 580 | 714 |
| SRAM 层 | 630 | 835 | 1,332 |
| HBM 288GB | 4,723 | 11,520 | 13,824 |
| 键合和封装 | 1,100 | 2,000 | 4,000 |
| 水冷块 | 150 | 300 | 600 |
| 供电部件、基板、测试 | 480 | 800 | 1,200 |
| 组装失败的损失 | 841 | 3,768 | 11,452 |
| **合计（8 个小芯片）** | **8,420** | **19,803** | **33,122** |
| 合计（2+2） | 8,340 | 19,213 | 31,110 |
| 合计（2+2，也使用有一个坏核心的长芯片） | 8,263 | 19,017 | 30,519 |

| 输入值 | 低 / 中 / 高 | 依据 |
|---|---|---|
| 一片 N2 晶圆 | 3 万 / 3.3 万 / 3.6 万美元 | 低值来自报道[49]，其余为假设 |
| 一片 N5 晶圆 | 1.6 万 / 1.75 万 / 1.9 万美元 | 低值来自报道[49]，其余为假设 |
| 缺陷（每 1cm²） | 0.05 / 0.10 / 0.20 | 假设 |
| HBM 每 1GB | 16.4 / 40 / 48 美元 | 低值为 2026 年的 HBM4，中间值为 HBM4E 预测的下限（每 1Gb 超过 5 美元），均来自 TrendForce[51]。高值为假设 |
| SRAM 层硅通孔（TSV）的额外成本 | 三种情况都是 20% | 假设 |
| 每个部件的接合成功率 | 99.5 / 99 / 98% | 假设 |
| 键合、冷却、测试 | 同上表 | 假设 |

- **成本大部分是 HBM。** 按中间值约占部件成本的 72%。作为对比，有估算认为 NVIDIA B200 的制造成本约为 6,400 美元[53]，不过那时 HBM 便宜得多。
- **组装失败代价很高。** 有一个部件接合失败，昂贵的 HBM 也要一起报废。如果先把核心和 SRAM 接合并测试，再与 HBM 合并，中间值会降到 18,408 美元。
- **2+2 几乎一样。** 看上去便宜约 3%，但像上面那样先测试时是 18,529 美元，优势就没有了。如果连有一个坏核心的长芯片也使用，则为 18,334 美元，仍然差不多。不过这类产品可用的核心较少，只能作为较低等级出售。

一次性的费用另算。从头设计一款 2nm 级芯片的费用曾被估算为约 7.25 亿美元[52]。一套掩模在 N3 上约为 1,500 万美元[50]，N2 应该更贵。2+2 还需要多一套计算芯片掩模。

## G. 性能和假想对比

计算代码：[`product.py`](../model/product.py)

### G.1 估算方法

- **功率：** 核心 480W + SRAM 45W + 转换损耗 58W + 外部连接和余量 100W（假设） + HBM 319W（35.4W × 9） = **1,002W**。35.4W 这个上限已计入转换损耗的热量。外部连接电路假设放在堆叠之外，所以这 100W 没有放进温度模型。如果放在堆叠里，上限会更低。
- **计算：** 我们从公开产品算出除存储器外每 1W 的计算量（8 位浮点，FP8）。B200 为 5.1，Rubin 为 9.4，MI455X 为 9.9TFLOPS/W。用后两者的平均值乘以我们的功率，得到 **6.6PFLOPS**。如果只有 B200 的水平，则为 3.5PFLOPS。
- **带宽：** 2.17TB/s × 9 = **19.5TB/s**。随转换器位置不同，在 18.6 至 19.8TB/s 之间。

### G.2 数字对比

以下是 2026 年 12 月 27 日查到的公开规格。**只有我们这一行是纸面估算，其余都是厂商公布的最大值。** 两者的可信程度不同。B200 是最高 1,200W 的版本，而在 HGX B200 主板上，NVIDIA 标出的是每个 GPU 4.5PF[44]。Rubin 用的是 NVIDIA 公布的单个 GPU 数值。同一页面上 HGX Rubin NVL8 的整机数值除以 8，约为每个 GPU 16.3PF 和 16.3TB/s。

| | 存储 | 带宽 | FP8 计算 | 功率 | 每 1,000 次运算的字节数 |
|---|---|---|---|---|---|
| **MADANG（纸面估算）** | 288GB | 19.5TB/s | 6.6PF | 1,002W | 2.97 |
| NVIDIA B200（1,200W 版本）[45] | 192GB | 8.0TB/s | 5.0PF | 1,200W | 1.60 |
| NVIDIA Rubin[44] | 288GB | 22.0TB/s | 17.5PF | 2,300W（分析媒体报道[46]） | 1.26 |
| AMD MI455X[47] | 432GB | 23.3TB/s | 20.1PF | 2,500W | 1.16 |

| 统一为 1kW | 带宽 | FP8 计算 |
|---|---|---|
| **MADANG（纸面估算）** | 19.5TB/s | 6.6PF |
| B200 | 6.7TB/s | 4.2PF |
| Rubin | 9.6TB/s | 7.6PF |
| MI455X | 9.3TB/s | 8.1PF |

我们也想按计算芯片面积对比，但 Rubin 和 MI455X 的准确面积没有公开。如果假设 Rubin 的两个芯片都用满曝光上限（858mm² × 2），则为每 1mm² 10.2TFLOPS，而 MADANG 的 968mm² 为 6.8TFLOPS。限制 MADANG 的是功率，不是面积。

### G.3 运行语言模型时

假设用 8 位运行 Llama 3.1 70B[54]。权重为 70.6GB，KV 缓存（对话内容的记忆）每个 token 为 2 × 80 层 × 8 × 128 = 163,840 字节。一个人积累 4,096 个 token 时为 0.67GB。我们对**所有芯片都同样**假设，带宽只能达到峰值的 70%，计算只能达到 50%。

一步所需的时间，取**读取存储器的时间和计算的时间中较长的一个**。64 人同时使用时，MADANG 如下。

- 要读的数据：70.6 + 64 × 0.67 ≈ 113.5GB。按 19.5TB/s 的 70% 读取，需要 8.3ms
- 计算：64 × 2 × 706 亿 ≈ 9.0 万亿次。按 6.6PFLOPS 的 50% 计算，需要 2.8ms
- 较长的是 8.3ms，这段时间产生 64 个 token，所以每秒约 7,700 个 token。如果转换器的热量分布在整个 SRAM 层，则约为 7,350 个

| 每秒 token 数 | 1 人生成 | 64 人生成 | 64 人生成，每 1kW | 输入处理 | 输入处理，每 1kW |
|---|---|---|---|---|---|
| **MADANG（纸面估算）** | 191 | 7,691 | 7,679 | 23,259 | 23,222 |
| B200 | 79 | 3,156 | 2,630 | 17,705 | 14,754 |
| Rubin | 216 | 8,680 | 3,774 | 61,969 | 26,943 |
| MI455X | 229 | 9,193 | 3,677 | 71,282 | 28,513 |

其他芯片的数字也不是实测值，而是把公开规格代入同一个公式得到的。

### G.4 MADANG 的不足

- **总计算能力约为最新芯片的三分之一。** 在处理长输入时，无论总量还是每 1kW，都不如 Rubin 和 MI455X。
- **每 1kW 生成速度的领先，并不是已经证实的优势。** 我们的功率是纸面估算，对方的功率则是包含芯片间连接和余量的最大值。
- **算力是借用别家产品的效率算出的。** 我们假设 MADANG 的核心与已有产品一样高效，但并没有真正设计核心。因此 6.6PFLOPS 更像目标，而不是结果。
- **没有散热余量。** 上面的数字对应 HBM 正好 85°C 的情况。要留余量，首先减少的就是带宽。
- **没有软件，也没有验证。** 实际产品的性能在这里会拉开很大差距。

所以我们认为，适合这个结构的用途不是训练或长输入处理，而是**看重带宽的 token 生成**。

## H. 水的流动

计算代码：[`water.py`](../model/water.py)

温度模型用 200,000W/m²K 这一个数表示冷却能力，并认为水处处都是 40°C。这里检查水是否真能做到。我们假设在 36×36mm 的板上并排开出宽 0.05mm、深 0.3mm 的水道，水道之间的壁厚 0.05mm，水流平稳（层流）。水道截面内的流动由程序直接求解。对正方形和 1:2 的水道，结果与教科书中的摩擦数值[55]一致。

**这样的冷却能力在计算上可以达到。** 这种水道约为 258,000W/m²K，高于我们使用的 200,000。

**水流经的路程必须短。** 每分钟流 5 升时，所需压力主要取决于水在窄水道里走多远。

| 板的划分方式 | 水流速度 | 压力损失 | 水泵功率 |
|---|---|---|---|
| 一次流过 36mm | 15.4m/s | 2,121kPa | 177W |
| 3 个区域，每个 12mm | 5.1m/s | 236kPa | 19.6W |
| **6 个区域，每个 6mm** | **2.6m/s** | **59kPa** | **4.9W** |
| 12 个区域，每个 3mm | 1.3m/s | 15kPa | 1.2W |

一次流过整块板在现实中行不通。分成 6 个以上区域则比较合理，2007 年的冷却器[1]也采用这种做法，水流路程约 3mm。因此，水冷块需要一层把水分送到许多短区域的结构，基本方案的图里没有画出，其尺寸在[改进版文章](madang-improved.zh.md)中确定。

**水也会变热。** 每分钟 5 升时，705W 会让水升温 2.0°C；在 85°C 上限时约有 900W，升温约 2.6°C。最初我们保守地假设整块板都等于出口水温，写成 HBM 速度约降低 8%。确定水道尺寸，并把沿途升温一起求解后，损失只有约 1%：每个堆叠的上限为 35.4W，HBM4E 为 2.17TB/s。更重要的是进水温度。本文的 40°C 指**进入芯片的水**。如果建筑供应的设施水是 40°C（ASHRAE W40），经过换热器后进入芯片的水约为 45°C，9 个 HBM 的合计会降到 16.7TB/s。详细计算见[改进版文章](madang-improved.zh.md)第 4 至 6 节。

**没有计入：** 分水层的压力损失、各水道流量不均、堵塞，以及中心柱内部的流动。

## I. 供电柱

计算代码：[`columns.py`](../model/columns.py)

C 节只计算了 SRAM 层内部的损失。这里加上柱子、焊点和平台。输送的功率为 583W，包括核心 480W、SRAM 45W 和转换损失 58W，6V 时为 97A。我们假设柱子是边长 1.2mm、高 0.85mm 的铜柱，两端用 SAC305 焊料[56]连接，电流从多少根柱子流入，就从同样多的柱子流回。

| | 四条边设柱子（52 根） | 两条边设柱子（26 根） |
|---|---|---|
| 每根柱子的电流 | 3.7A | 7.5A |
| 电流密度 | 2.6A/mm² | 5.2A/mm² |
| 柱子和焊点的损失 | 0.14mV | 0.29mV |
| 平台的损失 | 1.9mV | 3.7mV |
| SRAM 层的损失 | 8.9mV | 21.6mV |
| **往返合计** | **10.9mV（0.18%）** | **25.6mV（0.43%）** |

**柱子不是瓶颈。** 损失几乎都来自层内的薄布线。**这里也更正了一个计算错误。** 以前的版本把每根柱子的电流写成 1.7A 和 3.4A，原因是漏掉了转换损失，还把所有柱子都当成同一方向的电流通道。

**没有计入：** 焊料以外的接触电阻、各柱子电流不均、电流的快速变化，以及核心下方最后一级降压。

## J. 通信拥堵

计算代码：[`congestion.py`](../model/congestion.py)

A 节的延迟是网络空闲时的数值。这里假设每个核心随机向其他核心发送数据，数据包在每条链路前排队。每个格子边界在每个方向上可传 2TB/s，约等于本设计中一个 HBM 堆叠的速度，每个数据包为 256 字节。这些都是假设。我们用常见的排队公式计算，再逐个发送 15 万个数据包来模拟核对，两者最多相差约 5%。

| 最繁忙链路的占用程度 | 只用环 | 加上 SRAM 层通道 |
|---|---|---|
| 几乎空闲 | 9.6ns | 6.1ns |
| 50% | 9.7ns | 6.3ns |
| 80% | 10.2ns | 6.7ns |
| 95% | 12.4ns | 8.3ns |
| **某条链路占满时每个核心的通信量** | **1.75TB/s** | **2.67TB/s** |

**有了 SRAM 层通道，可传输的数据量也增加约一半。** 好处不只是延迟变短。

**不过中心是繁忙的位置。** 中心 HBM 的上方没有核心，它的数据全都要沿 SRAM 层横向送出。仅此一项就占用中心周围链路的 27%，每个核心的上限也从 2.67TB/s 降到 2.27TB/s。

**数据放在哪里也很重要。** 汇总各核心的部分结果很轻松，64 人同时使用时，估计每个核心约 20GB/s。但把 9 个 HBM 的全部数据都复制给 8 个核心是不可能的，因为每个核心都要接收 19.5TB/s。每个核心应主要处理正下方 HBM 里的数据。

**没有计入：** SRAM 区域内部的冲突、突发通信、有限的缓冲区和协议开销。真实网络会更早堵塞。

## K. 已有的研究和专利

2026 年 12 月 27 日，我们用网页搜索、Google Patents、Justia、arXiv 和 ResearchGate 查找了各个要素和整体组合，主要使用英文。下面的资料都亲自打开看过。**这只是相似资料的清单，不是法律意见，** 不判断能否取得专利，也不判断能否自由使用。

| 已有资料 | 相近之处 | MADANG 的不同之处 |
|---|---|---|
| IBM 专利 US 7,928,562（2008 年申请）[57] | **与 T 形水冷块最接近。** 把上层芯片分开，留出空隙，让盖板的一部分穿过空隙接触下层芯片 | 八个核心排成环，水冷块内有水道，下方是 SRAM 和 HBM |
| 谷歌专利 US 11,158,566（2019 年申请）[58] | **与环形排列最接近。** 芯片的计算部分围住温度较低的中心，上方放水冷板 | MADANG 的中心是开口，冷却块从中向下伸。谷歌专利的水冷板只在上方 |
| 佐治亚理工学院与 SK 海力士，2025 年[59] | **与供电方式最接近。** 逻辑芯片在 HBM 上，以 6V 供电，在逻辑电路附近降压 | 电力从侧面进入，不从下方穿过存储器 |
| Kepler Computing 专利 US 11,152,343（2019 年申请）[60] | 计算芯片在存储芯片上，最上方是散热器。两者之间的芯片可以是缓存 | 环形排列、中心冷却和侧面供电 |
| AMD 专利申请 US 2025/0157987（2023 年申请）[61] | 散热器在逻辑芯片上，逻辑芯片在 DRAM 上 | AMD 的电力从下方穿过存储器，也没有 SRAM 芯片 |
| 英特尔专利 US 8,547,769[62] | 向 3D 堆叠输送较高的电压，在每一层降压 | 从侧面供电 |
| 专利申请 US 2024/0162192[63] | 在核心下方的芯片里放缓存和电压转换器 | 下方的 HBM、环形排列和中心冷却 |
| 特斯拉专利申请 EP 4305937[64] | 冷却板的支脚可以滑动，吸收芯片之间的高度差。对我们同时接触两个高度的难题可能有参考价值 | 不是我们这样的堆叠结构 |
| UCLA 学位论文，2026 年[65] | 分析认为，HBM 上的 GPU 主要受供电限制，GPU 上的 HBM 主要受热限制 | 是分析，不是这种结构 |
| Tri-Stack-PIM[66]、LaMoSys3.5D[67]、ThAME[68] | 堆叠逻辑芯片和存储器的近期研究 | 三者在逻辑芯片和存储器之间都没有 SRAM 芯片 |

**总之，每个想法都能找到相近的先例，有些已超过 15 年。** 我们没有找到把环形排列、穿过中心的冷却、SRAM 层、下方的 HBM 和侧面供电全部结合起来的资料。没有找到，并不表示不存在。

**也有未能确认的内容。** 谷歌那份很长的专利，我们只读了摘要和开头约五分之一。以下资料没能打开：US 7,592,697（英特尔）、关于堆叠芯片上方电源层的 US 2023/0095063、关于混合键合 3D 存储器的 US 2025/0220925，以及 WO 2013/074484（美光）。其中一次 Google Patents 搜索约有 1,150 条结果，我们只看了第一页。韩文、中文和日文专利几乎没有查。

## 来源

1 至 23 号见[长文](madang-long.zh.md#来源)。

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

## 许可

文字、图片和模型代码采用 [CC BY-NC 4.0](../LICENSE)。
