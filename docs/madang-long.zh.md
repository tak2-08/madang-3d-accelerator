# MADANG：中心留空的 3D AI 加速器

[短文](../README.zh.md) | [English](madang-long.en.md) | **中文** | [한국어](madang-long.ko.md) | [日本語](madang-long.ja.md)

> 把 8 个计算核心排成方形圆环，再让一体式水冷块从空出的中心伸下去。核心下面是 SRAM，SRAM 下面是 HBM。

**本文是一个概念提案。** 没有真实芯片，也没有精细仿真。文中的温度和电压数字来自一个公开了假设的简易模型，[代码](../model/)一并附上。文中提到的公司与本提案无关。

**关于名字。** 韩国传统房屋（韩屋）的房间围绕着一个院子，韩语叫 madang。正因为中间是空的，它才有用。这个结构与它相似，所以取名 MADANG。

![装配图](../images/01-assembled.png)

## 0. 最初的想法

> "9개 작은 코어 합친 큰 네모 도넛형 코어가 있고, 그 중앙에는 쿨링 블록이, 합친 큰 코어 상단에도 쿨링 블록이, 큰 코어 사이드로는 전력 공급이, 코어 하단에는 sram이 데이터 통로 역할을 해주면서 동시에 hbm을 코어 열기로 보호하며, sram 아래에는 hbm이."

*译文：“由 9 个小核心合成一个方形甜甜圈状的大核心，它的中央有冷却块，合成后的大核心上方也有冷却块，大核心的侧面负责供电，核心下方的 SRAM 充当数据通道，同时保护 HBM 不受核心热量影响，SRAM 下面是 HBM。”*

一切都从这句话开始。下文对照已有研究和计算，对这个构想做了打磨。所有改动都列在[第 10 节](#10-相对原文的改动)。

## 1. 先说结论

- **结构：** 从上到下依次是 T 形水冷块、8 个核心、SRAM 层和 9 个 HBM。
- **各走各的路：** 热量从顶部和中心出去，核心供电从侧面进来，HBM 的供电和信号走底部。
- **得到的：** 中心多了一个不经过核心的散热出口，从侧面送入的电也不必走很远。
- **得不到的：** 总功率相同时，最高温度并不比填满的 3×3 更低。

## 2. 为什么是甜甜圈形

3×3 网格有九格。MADANG 在其中八格放核心，把中间一格让给冷却。理由有三个。

1. **每个核心都挨着外侧边。** 从侧面供电时，离电源最远的是中间的核心，而这里没有它。在从四边直接送入 0.75V 的模型中，填满的 3×3 压降为 93mV，甜甜圈形为 59mV。这个差距里也包含少了一个核心的影响。把总功率调成相同后是 83mV 对 59mV，也就是仅靠布局就减少了约 29%。
2. **下层的热量有了出口。** 如果上面排满核心，SRAM 和 HBM 的热量就必须穿过发热的核心。中心留空，就多了一条不经过核心的路。
3. **水冷块有了落脚处。** 原本只覆盖顶面的冷却板，可以在中心直接接触 SRAM 层。

**代价也是有的。** 要放弃一格计算面积。相对的核心离得更远，平均传输距离从 2.0 格增加到 2.29 格，跨过空洞的信号还得走 SRAM 层。使用小芯粒能提高良率，但这个好处不靠甜甜圈形也能得到。

## 3. 为什么在核心和 HBM 之间放 SRAM

最初考虑的理由有两个。

**数据通道。** 这个理由完全站得住。SRAM 预先从 HBM 取来权重，充当各核心共享的缓存，也是核心之间的信号跨过空洞的桥。打磨过程中它又多了一个角色：略微伸出核心之外的边缘，成了接收侧面供电的搁板。

**保护 HBM 不受热。** 这个理由需要修正。SRAM 层是硅，它不会挡住热量，而是很擅长把热量摊开。而且 HBM 自己也发热，这些热量必须向上散出去。我们试着在 SRAM 和 HBM 之间加一层隔热层，HBM 最高温度反而从 76°C 升到了 119°C。

所以 SRAM 不是盾牌，而是**缓冲层**。假设每个核心有一半功率集中在 3×3mm 的区域，有 SRAM 层时 HBM 最高温度约低 2°C（从 77.7°C 降到 75.8°C）。有帮助，但不大。把 SRAM 放在中间，最重要的理由是数据，而不是热。

## 4. 结构

![剖切图](../images/02-cutaway.png)

![分解图](../images/03-exploded.png)

| 编号 | 部件 | 作用 |
|---|---|---|
| 1 | 一体式 T 形水冷块 | 顶板和中心柱是同一个零件，水道一直通到柱子里 |
| 2 | 8 个计算芯粒 | 排成方形圆环 |
| 3 | SRAM 层（4 块） | 共享缓存、核心间通道、接收供电的搁板 |
| 4 | 冷却座 | 水冷块的柱子接触 SRAM 的位置 |
| 5 | 9 个 HBM | 空洞下方也有一个，它是最凉的 |
| 6 | 边缘供电柱 | 支撑搁板，同时把核心供电送上去 |
| 7 | 侧面供电轨 | 核心专用的高电压输入 |
| 8 | 封装底座 | HBM 的供电和信号从这里进入 |
| 9 | 进水口和出水口 | |
| 10、11 | 扩展方案的部件 | 底面水冷板、HBM 侧面水冷环 |

所有图片都出自[同一个模型](../model/build_model.py)。为了看清各层，厚度被大幅夸大，属于概念图，不是实际比例。芯粒尺寸假设为 11×11mm。

SRAM 层约为 36×36mm，超过光刻机一次能曝光的大小（约 858mm²）。因此把它分成四块，让每块都有一个角接触中心的冷却座。位于四条边上的核心把相邻的两块连接起来。

## 5. 热量往哪里走

![剖面图：红色和蓝色是热量，橙黄色是核心供电，绿色是 HBM 供电和信号](../images/04-section.png)

图中**红色**是经过核心散出的热量，**蓝色**是从中心散出的热量，**橙黄色**是核心供电，**绿色**是 HBM 的供电和信号。

顶板和中心柱不分开制造，而是做成一个整体。两者之间没有接合面，热量受到的阻碍也就少一些。这个冷却块不只冷却核心，**也会冷却下方的一部分 SRAM 和 HBM。**

以下是假设每个核心 60W、每个 HBM 20W、水温 40°C 的计算结果。

| 情况 | HBM 最高 | 中心 HBM 平均 |
|---|---|---|
| 甜甜圈形，中心只做填充 | 97.8°C | 93.3°C |
| T 形块，普通水冷板水平 | 75.8°C | 61.7°C |
| **T 形块，微细水道（基本方案）** | **67.3°C** | **53.8°C** |
| 填满的 3×3，微细水道，总功率相同 | 66.3°C | 63.4°C |

- **效果最大的是中心。** 中心的 HBM 比填满的 3×3 凉约 10°C。
- **核心正下方只得到少量帮助。** 热量在 HBM 里横向传得不错，但 HBM 非常薄。所以外圈 HBM 的热量大部分仍要经过核心散出。
- **甜甜圈形在最高温度上并不占优。** 降低最高温度的是微细水道，不是甜甜圈形。

那么凉爽的位置该用来做什么？**把发热的电路搬到那里。** 把存储链路、控制器和电压转换器的 80W 热量从核心下方移到中心柱下方后，SRAM 最高温度从 81°C 降到 69°C，核心从 75°C 降到 64°C（按普通水冷板计算）。代价是中心的 HBM 会升到 77°C。在散热方面，我们认为这是甜甜圈形最实用的优点。

我们假设的微细水道冷却能力（每平方米每 1°C 为 20 万 W），与 2007 年公开的一款硅微细水道冷却器的估算值相近[1]。不过那个装置的面积只有我们的约四分之一。要达到同样的性能，水量也要约 4 倍，大约每分钟 5 升。

## 6. 电怎么送进去

把核心叠在存储器上的结构已经有人研究，它最大的弱点就是供电。从下面上来的电必须穿过存储器，电压会损失很多[2]。最初想法中的**侧面供电**，正好回答了这个问题。

- **核心供电走侧面。** 侧面供电轨接收 48V，先降到约 6V。边缘的柱子把电送上 SRAM 搁板，在核心正下方完成最后一次降压。
- **HBM 的供电和信号走底部。** 两条路互不重叠，核心的大电流不用穿过 HBM。

向核心和 SRAM 输送 525W，48V 时约为 11A，6V 时约为 88A。由 52 根柱子分担，每根约 1.7A。以 6V 横穿这一层时，压降只有 0.1% 左右，而直接送 0.75V 则接近 8%。**从侧面接收较高的电压，是这个结构成立的前提。**

搁板是很薄的硅片，悬空伸出去容易碎裂，所以用柱子支撑，并在空隙里填充塑封料。按 90% 的转换效率计算，仅转换器就会多产生约 58W 的热量。应尽量在供电轨一侧多降压，层内的转换器则要放在冷却好的位置。

## 7. 三种扩展方案

### 7.1 环绕 HBM 侧面的水冷环

![HBM 侧面水冷环](../images/06-option-ring.png)

这个方案在 T 形块之外，再用一个甜甜圈形水冷环（11）包住 HBM 的侧面。SRAM 搁板从环的上方越过，所以核心供电仍可从侧面进入。

效果不大。HBM 最高温度从 67.3°C 降到 66.5°C，用普通水冷板时从 75.8°C 降到 74.5°C。HBM 高度只有约 0.7mm，侧面积约为底面积的 8%。因此基本方案选择把侧面留给供电，而不是冷却。如果 HBM 变得更高，水冷环的价值也会稍微增加。

### 7.2 连底面也冷却

![底面水冷](../images/05-option-underside.png)

这个方案在 HBM 下面也加一块水冷板（10）。它的效果最大。HBM 最高温度从 67°C 降到 51°C，即使把每个核心提高到 150W，也只有 61°C。

问题在于，供电和信号进出的底面被挡住了。原理上可行，做法是**把所有电的通路都移到边缘。** 先用边缘的柱子送到 SRAM 层，再向上分给核心，向下分给 HBM。代价是边缘很窄，信号数量受限，而且 HBM 需要重新设计，改为从上方接收供电和信号。让电极从水道之间穿过的硅冷却板，也已有人研究过[3][4]。

### 7.3 用低功耗 LPDDR 代替 HBM 堆叠

既然问题是发热，换成低功耗 DRAM 会怎样？如果每个堆叠的存储功率从 20W 降到 10W，存储层的最高温度就从 67°C 降到 59°C。存储功率是最有效的调节手段之一。

但只靠 LPDDR 这个名字解决不了问题。有一项估算认为，不计连线等部分，DRAM 本身每 1 比特的能量，HBM 是 4.6pJ，LPDDR5X 是 5.0pJ，两者相近（数值来自不同世代的产品）[5]。LPDDR 功耗低，很大程度上是因为带宽低。要真正获益，需要做到两点。

- **垂直方向的宽连接。** Qualcomm 的 HBC 就是这个方向。它把 LPDDR5X 叠在计算芯片上，公司称每瓦带宽超过 HBM4 的 5 倍。首款产品的样品预计在 2027 年上半年推出[6]。
- **在存储器内部计算。** 三星的 LPDDR5X-PIM 内部带宽为 614GB/s，是外部 76.8GB/s 的 8 倍[7]。搬运的数据少了，就有节能的空间，但我们看到的资料里没有功耗数字。

据称 LPDDR6 的能效比 LPDDR5X 最多高 21%[8]。有帮助，但还不到减半。因此，看重带宽的基本方案仍用 HBM，**宽连接堆叠的 LPDDR 则作为面向推理的低功耗变体**提出。

## 8. 哪家公司的哪种工艺合适

以下是我们仅根据公开资料得出的看法（截至 2026 年 12 月 27 日），不代表任何公司参与或认可。

| 层 | 推荐组合 | 备选：全部用三星 | 目前状态 |
|---|---|---|---|
| 核心 | 台积电 N2P，之后 A16 | 三星 SF2P，之后 SF2Z | N2 于 2025 年第四季度开始量产。A16 推迟到 2027 年[9]。采用背面供电的 SF2Z 计划在 2027 年推出[10] |
| SRAM 层 | 台积电 N5 或 N3 级 | 三星 4nm 级 | SRAM 从最新工艺中获益不多，所以选了更早的工艺 |
| 核心与 SRAM 键合 | 台积电 SoIC | 三星 3D Cube-H | SoIC 已达到 6µm 间距[11]。据报道 3D Cube-H 的目标是 2027 年初完成开发[12] |
| HBM | SK 海力士 HBM4/HBM4E | 三星 HBM4 | SK 海力士于 2026 年 12 月 27 日宣布开始量产 8 层 HBM4E[13]。三星于 2026 年 2 月出货 HBM4[14]。美光正在扩大 HBM4 产量，HBM4E 处于送样阶段[15] |
| 组装 | 台积电 CoWoS | 三星自有封装 | CoWoS 正在生产 5.5 倍单次曝光尺寸的产品[16] |

**我们推荐台积电加 SK 海力士。** 核心、SRAM 层、键合和组装可以由一家代工厂统一协调，SK 海力士也表示从 HBM4 的基础芯片开始采用台积电的逻辑工艺[13]。**备选是三星。** 优点是逻辑、HBM 和封装都在一家公司，弱点是关键的键合技术仍在开发中。

**英特尔有最接近的量产实例。** Xeon 6+（Clearwater Forest）把 12 个 18A 计算芯片块叠在 3 个 Intel 3 基础芯片块上，L3 缓存就在基础芯片块里[17]。它与 MADANG 的上半部分相似。

**目前还没有公司推出的部分**（在我们查找的范围内）如下。

- 把逻辑和 SRAM 层一次键合到多个 HBM 上的工艺
- 绕开 HBM 上升的高电压边缘供电柱
- 同时接触两个不同高度表面的一体式水冷块

## 9. 已有的东西和不同之处

单个部件都不新鲜，下面这些更早出现。

- **d-Matrix Raptor：** 把计算芯片叠在 DRAM 上，从上方冷却。这是最接近的例子[18]。
- **Qualcomm HBC：** 把 LPDDR 叠在计算芯片上。顺序相反，计算芯片在 DRAM 下面[6]。
- **imec 的 HBM-on-GPU 研究：** 分析了把 HBM 叠在 GPU 上的结构，通过降低时钟频率、双面冷却等多项措施，把最高温度从 141.7°C 降到 70.8°C[19]。
- **AMD 9800X3D、富士通 MONAKA：** 把 SRAM 芯片放在核心下面[20][21]。

MADANG 增加的是组合：**核心排成环，一体式水冷块穿过空洞伸到 SRAM，侧面只留给核心供电。** 我们没有找到完全相同的组合。但我们不主张这是世界首创，也没有查遍所有专利。

## 10. 相对原文的改动

| 原文 | 改动 | 理由 |
|---|---|---|
| 9 个核心 | 8 个核心加中心 1 格冷却 | 3×3 空出中心后剩 8 个 |
| 中央和上方的冷却块 | 带水道的一体式 T 形块 | 去掉接合面，带走更多热量 |
| SRAM 保护 HBM 不受热 | 数据通道兼缓冲层 | 挡住热量会让 HBM 更热 |
| 侧面供电 | 核心专用的高电压侧面供电，HBM 从底部供电 | 低电压时损耗大 |
| 热量“彻底阻断”、数据“无延迟”供应（初稿用语） | 冷却一部分、缩短距离 | 无法证实，因此删去 |

## 11. 坦白说

- **HBM 功率可能估低了。** 20W 取自公开资料的 15~30W 范围[22]。HBM4 全速运行时可能更高。30W 时最高温度为 76°C，60W 时达到 100°C，超过 DRAM 通常的上限 85°C。
- **高度对齐。** 一体式冷却块必须同时接触核心顶面和 SRAM 顶面。如何填补几十 µm 的差异，是一道难题。
- **热膨胀。** 铜和硅的膨胀程度不同，应力会在中心柱周围积累。用硅制作冷却块也是一个候选方案。
- **水的问题。** 需要解决窄水道的压力损失、堵塞和漏水。把水温降到 25°C，HBM 最高温度可降到 52°C，但可能结露。
- **侧面供电。** 高电压柱、搁板强度，以及转换器的发热和尺寸都没有验证。
- **外部信号。** 核心的外部信号要么穿过 HBM，要么走边缘。两条路都有代价。
- **组装良率。** 装上 8 个芯粒、4 块 SRAM 和 9 个 HBM 共需 21 次键合。即使每次成功率为 99%，全部成功的概率也只有 81%。小芯粒带来的好处可能在组装时失去。
- **模型的局限。** 没有计算水的流动和复杂的功率分布。这些数字只用来看方向。

这个结构最先要确认三件事：高电压侧面供电是否可行，冷却块能否在两个高度上都接触良好，HBM4 全速运行时能否守住 85°C。

## 12. 计算方法

文中的温度和电压由 [thermal.py](../model/thermal.py) 和 [power.py](../model/power.py) 算出。这里写明解了什么方程、输入了哪些值，并给出一个可以用计算器跟着算的例子。

### 12.1 温度：解的是什么方程

我们计算的是经过足够长时间、温度不再变化的状态。这时在任何一点，**流入的热量加上该处产生的热量，等于流出的热量**。写成公式，就是带热源的稳态热传导方程。

```math
\frac{\partial}{\partial x}\left(k_{xy}\frac{\partial T}{\partial x}\right)+\frac{\partial}{\partial y}\left(k_{xy}\frac{\partial T}{\partial y}\right)+\frac{\partial}{\partial z}\left(k_{z}\frac{\partial T}{\partial z}\right)+q=0
```

- $`T`$：温度（°C）
- $`k_{xy}`$、$`k_z`$：横向和纵向的热导率（W/mK）。数值越大，热量越容易流动。HBM 由多层 DRAM 叠成，纵向导热差得多，所以把两者分开
- $`q`$：每 1m³ 产生的热量（W/m³），即核心、SRAM、HBM 的功率除以各自的体积

### 12.2 分成小格

为了用计算机求解，我们把结构分成小格（有限体积法）。结构左右、前后都对称，所以只计算四分之一，即 18×18mm。横向是 36×36 个 0.5mm 的格子，纵向 18 层，共 23,328 格。相邻两格之间流过的热量与温差成正比。

```math
Q_{ab}=G_{ab}\,(T_a-T_b)
```

$`G`$ 表示热量流动的难易程度（W/K）。左右相邻的格子取两个热导率的调和平均，上下相邻的格子把各自半格的热阻串联相加。

```math
G_{side}=\frac{2k_ak_b}{k_a+k_b}\,t \qquad G_{up}=\frac{s^2}{\dfrac{t_a}{2k_a}+\dfrac{t_b}{2k_b}}
```

- $`s`$：格子的横向尺寸（0.5mm）
- $`t`$：层的厚度。横向流动时，面积 $`s\,t`$ 除以距离 $`s`$，只剩下 $`t`$

### 12.3 水带走的热量

我们没有直接计算水的流动，而是用一个数 $`h`$ 表示：表面比水高 1°C 时，水从 1m² 带走多少热量。

```math
q''=h\,(T_s-T_w) \qquad G_w=\frac{s^2}{\dfrac{1}{h}+\dfrac{t}{2k}}
```

- $`q''`$：通过 1m² 的热量（W/m²）
- $`T_s`$、$`T_w`$：表面温度和水温

上板对整个顶面使用这个公式。基本方案的**中心柱**，在 SRAM 上方的接触层（0.06mm）之上有一层 0.05mm 的铜，水也从这里带走热量。我们没有逐条画出水道，其效果包含在按底面积计算的 $`h`$ 里。使用普通水冷板时，柱子按实心铜处理。底面只有很弱的冷却，外侧面不散热。

### 12.4 求解与核对

让每一格的热量收支平衡，就得到有 23,328 个未知数的方程组。

```math
\sum_{b}G_{ab}(T_a-T_b)+G_w(T_a-T_w)=Q_a \quad\Rightarrow\quad A\,\theta=Q,\quad \theta=T-T_w
```

$`Q_a`$ 是格子 $`a`$ 产生的热量，$`G_w`$ 只存在于接触水或外部空气的格子。我们用共轭梯度法求解，直到误差降到十亿分之一。然后核对了两点。

- **热量总和**：输入的 705W 与流出的热量相差超过 0.1% 时，程序会停止
- **格子大小**：把横向格子减半到 0.25mm，基本方案的 HBM 最高温度只变化 0.03°C

### 12.5 输入的值

| 项目 | 数值 | 依据 |
|---|---|---|
| 核心功率 | 60W × 8 | 假设 |
| SRAM 功率 | 5W × 9 | 假设 |
| HBM 功率 | 20W × 9 | 从公开的 15 至 30W 范围中选取[22] |
| HBM 热导率（横向 / 纵向） | 100 / 7 W/mK | 实测值[23] |
| HBM 高度 | 0.72mm | 假设。改为标准上限 0.775mm，只升高约 0.6°C |
| 硅 / 铜的热导率 | 120 / 390 W/mK | 常见材料数值 |
| 模塑料的热导率 | 0.8 W/mK | 假设 |
| HBM 与 SRAM 之间的键合层 | 0.05mm, 2 W/mK | 假设 |
| SRAM 与核心之间的键合层 | 0.01mm, 2 W/mK | 假设 |
| 核心与冷却块之间的接触层 | 0.05mm, 5 W/mK | 假设 |
| SRAM / 核心 / 铜板厚度 | 0.1 / 0.15 / 2mm | 假设 |
| 普通水冷板的 h | 50,000 W/m²K | 假设 |
| 微细水道的 h | 200,000 W/m²K | 接近公开的估算值[1] |
| 底面的 h 和外部温度 | 100 W/m²K, 40°C | 假设 |
| 水温 | 40°C | 假设 |

芯片为 11×11mm，间距 12mm。加入隔热层的情况，是把 HBM 与 SRAM 之间的键合层换成 0.1mm、0.3W/mK 的一层。

### 12.6 跟着手算一遍

假设热量只笔直向上流，来算基本方案中外圈 HBM 最底部的温度。芯片面积为 0.000121m²。每 1m² 的热量，HBM 是 165,000W，SRAM 是 41,000W，核心是 496,000W，合计 702,000W。每一层升高的温度等于**每 1m² 的热量 × 厚度 ÷ 热导率**。

| 层（从下到上） | 计算 | 温差 |
|---|---|---|
| HBM 内部 | 165,000 × 0.00072 ÷ (2 × 7) | 8.5°C |
| HBM 与 SRAM 之间的键合层 | 165,000 × 0.00005 ÷ 2 | 4.1°C |
| SRAM | 186,000 × 0.0001 ÷ 120 | 0.2°C |
| SRAM 与核心之间的键合层 | 207,000 × 0.00001 ÷ 2 | 1.0°C |
| 核心 | (455,000 × 0.00005 + 702,000 × 0.0001) ÷ 120 | 0.8°C |
| 接触层 | 702,000 × 0.00005 ÷ 5 | 7.0°C |
| 铜板 | 702,000 × 0.002 ÷ 390 | 3.6°C |
| 水 | 702,000 ÷ 200,000 | 3.5°C |
| **合计** |  | **28.7°C** |

- HBM 要除以 2，因为热量不是全部从底部进入，而是在整个高度上均匀产生
- 通过 SRAM 的是 HBM 的热量加上 SRAM 自身热量的一半
- 假设核心的热量产生在最下面的 0.05mm，所以通过这一层的是下方传来的热量加上核心热量的一半

水温 40°C 加上 28.7°C，等于 **68.7°C**。模型的结果是 **67.3°C**，低 1.4°C，因为模型中热量也会向侧面扩散，还有约 3W 从底面流出。换成普通水冷板，手算为 79.3°C，模型为 75.8°C，差距更大。冷却越弱，热量在铜板中向侧面扩散得越多。

从这张表也能看出该改进哪里。HBM 内部（8.5°C）和接触层（7.0°C）是最大的两道关。

### 12.7 电压下降

电的计算用了同样的方法。把从四边供电的 36×36mm 铜板分成 144×144 个 0.25mm 的格子。

```math
\frac{1}{R_s}\left(\frac{\partial^2 V}{\partial x^2}+\frac{\partial^2 V}{\partial y^2}\right)+J=0 \qquad R_s=\frac{\rho}{d}
```

- $`V`$：从边缘到该点下降的电压
- $`J`$：每 1m² 核心消耗的电流（A/m²）
- $`R_s`$：铜板的方块电阻。电阻率 $`\rho`$（1.72×10⁻⁸Ωm）除以厚度 $`d`$（20µm），等于 0.00086Ω

电流有去有回，所以结果要乘以 2。这也可以手算估计。一个核心在 0.75V 下消耗 60 ÷ 0.75 = 80A。如果电流只从一条边进入，并在 12×12mm 的格子里均匀消耗，则为：

```math
2\times\frac{R_s\,I}{2}=2\times\frac{0.00086\times 80}{2}\approx 0.069\ \mathrm{V}
```

手算为 69mV，模型为 59mV，因为模型中还有电流绕经旁边格子的铜流入。柱子和触点的电阻设为 0，所以比实际乐观。

### 12.8 其他说明

- 把 9 个 HBM4 的标准数值简单相加为 18TB/s。使用 36GB 产品时容量为 324GB。这不代表实际性能
- 我们还附上了[检查结果](../model/sensitivity.txt)，确认改变假设后高低顺序是否保持不变

## 来源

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

## 许可

文字、图片和模型代码采用 [CC BY-NC 4.0](../LICENSE)。核心想法由 tak2-08 提出，调研、计算、绘图和文字整理得到了 AI 的帮助。

联系方式：[dsclub2023@gmail.com](mailto:dsclub2023@gmail.com)
