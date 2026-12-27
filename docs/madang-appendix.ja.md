# MADANG 付録：通信、配置、メモリ、費用、性能

[長い記事](madang-long.ja.md) | [English](madang-appendix.en.md) | [中文](madang-appendix.zh.md) | [한국어](madang-appendix.ko.md) | **日本語**

長い記事で短く触れた計算を詳しく書いた。**すべて机上の見積もり**で、実際のチップや精密なシミュレーションの結果ではない。表の「出典」は公開資料から取った値、「仮定」は私たちが決めた値だ。出典の1~23番は[長い記事](madang-long.ja.md#出典)に、24番からはこの文書の終わりにある。

## A. コア間の通信

計算コード：[`noc.py`](../model/noc.py)

![コア間の二つの経路](../images/07-core-routes.png)

A(赤)はコアに沿って輪を回る経路、B(青)はSRAM層で柱の下を通る経路だ。

### A.1 距離

| 配置 | 平均マス数 |
|---|---|
| すべて埋めた3×3、コア9個 | 72 ÷ 36 = 2.00 |
| 輪、コア8個 | 64 ÷ 28 = 2.29 |
| 輪 + 柱の下を通る経路 | 60 ÷ 28 = 2.14 |

マス数だけなら利点は小さい。それより大きいのは**チップの境界を何回越えるか**の違いだ。輪に沿うと1マスごとにチップを乗り換えるが、同じSRAMの中では乗り換えがない。

### A.2 入力値

| 項目 | 遅延 | エネルギー | 根拠 |
|---|---|---|---|
| チップ内の配線 | 1mmあたり0.10ns | 1mmあたり0.10pJ/bit | 遅延は仮定、エネルギーは出典[27] |
| ルーター回路1個 | 1.0ns | 含めず | 仮定 |
| チップの境界を越える | 2.0ns | 0.25pJ/bit | 出典[25]の目標値 |
| 層を1回上下する | 0.4ns | 0.05pJ/bit | [20][26]をもとに私たちが見積もり |
| SRAMを読む | 3.6ns | 1.6pJ/bit | 遅延は出典[28]、エネルギーは[27]から換算 |
| HBMを読む | 344ns | 3.44pJ/bit | 出典[29][30]、GPUで測った全経路の値 |

### A.3 手計算の例

1マスは12mmなので、配線1.2nsとルーター1.0nsを足して**2.2ns**だ。

- **隣のコアへ直接：** 2.2 + 境界2.0 = 4.2ns
- **輪に沿って向かい側へ：** 4マス × 4.2 = 16.8ns
- **柱の下を通って向かい側へ：** 2マス × 2.2 + 上下0.8 + 中央でタイルを越える2.0 = 7.2ns

中央の上にはSRAM 4枚をつなぐコアがない。そのためタイル同士をつなぐ接続を別に作る必要があり、上の2.0nsがその分だ。

### A.4 結果

| 配置 | SRAM層の経路 | 平均 | 最悪 | 平均エネルギー |
|---|---|---|---|---|
| 小さなチップ8個 | なし | 9.60ns | 16.8ns | 3.31pJ/bit |
| **小さなチップ8個** | **あり** | **6.11ns** | **11.2ns** | **2.75pJ/bit** |
| 長い2個 + 小さい2個 | なし | 7.31ns | 12.8ns | 3.03pJ/bit |
| 長い2個 + 小さい2個 | あり | 5.71ns | 10.4ns | 2.70pJ/bit |

混雑がないとき、信号一つが進む時間だ。実際の製品はもっと遅い。たとえば、チップレットの下の層に通信網を敷いた研究チップINTACTでは、隣のチップレットまで7.2ns、25mmを渡るのに15.2nsかかった[24]。そのため、絶対値よりも**配置による差**を見るほうがよい。

### A.5 経路が短くなり、往復も減る

SRAM層には二つの異なる効果がある。

1. **経路が短くなる。** 上の表が示すのはこの効果だ。
2. **HBMへ行く回数が減る。** 8個のコアが同じデータを使うとき、HBMから8回読むと1ビットあたり27.5pJかかる。1回だけ読んでSRAMに置き、分けて使えば15.4pJで、約44%減る。待ち時間も344nsから数~十数nsになる。

| 作業 | 効果 |
|---|---|
| 同じ重みを複数のコアに配る | 大きい。1回読んで分ける |
| 各コアの部分結果を足し合わせる(all-reduce) | 大きい。大規模言語モデルはトークンごと、層ごとに2回行う[31] |
| KVキャッシュを複数のコアが一緒に読む | ある。ただしSRAMに収まる分だけ |
| 各コアがHBMから別々のデータを続けて読む | ほとんどない。HBMの帯域幅で決まる |
| 隣のコアとの小さな信号 | ない。むしろ遅い。下を参照 |

### A.6 限界

- **SRAMの読み書きにも時間がかかる。** 隣のコアへは直接接続なら4.2ns、SRAMに書いてから読むと10.2nsだ。だから**隣のコア同士の直接接続は残すべきだ。**
- **混雑すると遅くなる。** 複数のコアが同じSRAMの区画や中央の通路を同時に使うと、順番待ちになる。この計算には含めていない。
- **データの整合性を保つ必要がある。** ハードウェアで行えば回路と信号が増え、ソフトウェアで行えばコンパイラの仕事が増える。
- **容量は約1.1GBと見積もった。** AMDのV-Cacheの密度[26]に、面積の半分だけを使えるという仮定を当てはめた値だ。70Bモデルの重み(約71GB)は入らない。
- **通信網も熱を出す。** 幸い、中央の通路は冷却がいちばん良い柱の下にある。

まとめると、SRAM層は**遅延を減らすが、なくすわけではない。**

## B. 長いチップ2個と小さなチップ2個

計算コード：[`layout22.py`](../model/layout22.py)、[`variants.py`](../model/variants.py)

![長いチップ2個と小さなチップ2個で作った輪](../images/08-variant-2plus2.png)

コア3個を一列に並べた長いチップ2個(12)と小さなチップ2個(13)で同じ輪を作る。露光装置が一度に焼き付ける面積は26×33mmなので[34]、長い辺は最大33mmとした。切断の余白を残して、長いチップは**32.8×11mm(361mm²)**、小さなチップは11×11mm(121mm²)で計算した。

### B.1 チップの歩留まり

歩留まりは e<sup>−欠陥密度 × 面積</sup> で見積もった。1cm²あたり欠陥が0.1個なら、小さなチップは e<sup>−0.121</sup> = 88.6%、長いチップは e<sup>−0.361</sup> = 69.7%だ。

| 欠陥(1cm²あたり) | 小さなチップ | 長いチップ | 長いチップでコア2個以上が正常 | 1組に必要なシリコン(8個 / 2+2 / 2+2でコア停止可) |
|---|---|---|---|---|
| 0.05 | 94.1% | 83.5% | 99.0% | 1,028 / 1,121 / 986mm² |
| 0.10 | 88.6% | 69.7% | 96.4% | 1,093 / 1,308 / 1,021mm² |
| 0.20 | 78.5% | 48.6% | 88.2% | 1,233 / 1,793 / 1,126mm² |

チップが大きくなるほど歩留まりは**下がる**。5nmプロセスに欠陥密度0.11を使った研究がある[32]。ただし、長いチップに不良のコアが1個あっても、そのコアを止めて下位の製品として使えるなら、長いチップのほうが有利になる。AMDの演算チップも40個のユニットのうち38個だけを使う[35]。

### B.2 組立の歩留まり

接合する部品は21個から17個に減る。1個あたり99%なら、0.99<sup>21</sup> = 81.0%と0.99<sup>17</sup> = 84.3%だ。ただし、一度に接合する面積が広いほど失敗も増えうるので[33]、長いチップにも同じ99%を当てたのは楽観的な仮定だ。

### B.3 通信、熱、応力

- **通信：** チップの境界が8か所から4か所に減る。SRAM層の経路がなければ、平均の遅延は24%短い(9.60nsから7.31ns)。経路があると差は約7%に縮まる(6.11nsと5.71ns)。
- **熱：** ほとんど変わらない。同じHBMの上で最高68.4°Cとなり、小さなチップ8個の67.3°Cに近い。
- **反り：** 長くて薄いチップは反りやすく、材料ごとに伸び方が違うため、両端の接合部に大きな力がかかる。これは計算していない。
- **電力：** 長いチップは長い辺全体が外側に接するので、側面給電によく合う。
- **マスク：** チップが2種類なので、マスクも2組必要だ。小さなチップを入出力や制御に使えばこの費用に見合う価値が出るが、演算用の2マスを失う。
- **SRAM層：** 今の4枚をそのまま使える。
- **次世代の装置：** High-NA EUVは一度に焼き付ける面積が半分(26×16.5mm)なので、長いチップは入らない[34]。

大きさをまったく同じ(長さ32.8mm、チップ間隔1mm)にそろえても、結論は似ている。小さなチップ8個は1個113mm²、合計903mm²で歩留まり89.3%、2+2は合計964mm²で演算面積が7%広い。

### B.4 判断

| 目標 | 合う配置 |
|---|---|
| チップの歩留まり、マスク1組、次世代の露光装置 | 小さなチップ8個 |
| SRAM層に通信網を置かない単純な設計 | 2+2 |
| 組立の段階を減らす、または不良のコアを止めて下位の製品として売る | 2+2 |

**基本案は小さなチップ8個のままとした。** SRAM層の経路があると2+2の遅延の利点は小さくなり、費用もほぼ同じだからだ(F節)。

## C. コアの外へはみ出した縁

計算コード：[`variants.py`](../model/variants.py)、[`power.py`](../model/power.py)

![縁まで下りる水冷ブロック](../images/09-ledge-rim.png)

HBM4級のスタックは約12.8×11mmで[37]、一方向が演算チップより広い。そのまま敷くと、下の層は約39.5×35mmになり、二つの辺でコアの外へ約2.2mm、残りの二辺で約1.1mmはみ出す。ここのSRAMに水冷ブロックの枠(14)を下ろして触れさせた。HBMはスタックあたり20Wだ。

| 場合 | HBM最高 | 触れる面積 |
|---|---|---|
| 小さなチップ8個、枠なし | 68.8°C | 0 |
| **小さなチップ8個、広い二辺** | **65.1°C** | 140mm² |
| 2+2、枠なし | 69.4°C | 0 |
| 2+2、広い二辺 | 66.0°C | 140mm² |
| 2+2、狭い二辺 | 68.8°C | 59mm² |
| 2+2、四辺すべて | 64.4°C | 193mm² |

**広い二辺は効果があり、狭い二辺はほとんど効果がない。** 広い二辺だけで3.7°C下がる。85°Cを守りながら使えるメモリの電力に直すと、スタックあたり37.1Wから47.0Wへ27%増える。

残りの二辺だけから電力を入れると、電圧降下はどうなるか。

| 電圧 | 四辺から | 二辺から |
|---|---|---|
| 0.75V | 58.7mV(7.8%) | 142mV(19.0%) |
| 6V | 7.34mV(0.12%) | 17.8mV(0.30%) |

6Vで受けるなら、二辺だけでも大きな問題はない。だから**広い二辺は冷却、残りの二辺は電力**がいちばん良い使い方だ。

- **変換器は縁に置かないほうがよい。** そこで0.75Vまで下げると、上の表のように8~19%を失う。最後の変換器はコアの真下に置き、縁には高電圧の柱とコンデンサを置く。必要な面積は、700Aを1mm²あたり10A[36]で割って約70mm²だ。
- **そのほかの使い道：** 外部信号の回路、試験用の端子、水冷ブロックの密封と支え。

## D. HBMの世代と専用メモリ

### D.1 どの世代を使うか

スタックを最高速度で動かすときの電力をモデルに入れた。電力 = 帯域幅 × 1ビットあたりのエネルギー × 8。HBM4Eなら4.0TB/s × 2.05pJ × 8 ≈ 66Wだ。

| 世代 | スタックあたりの帯域幅 | 1ビットあたりのエネルギー | スタックあたりの電力 | HBM最高 |
|---|---|---|---|---|
| HBM3E | 1.2TB/s | 3.44pJ、出典[30] | 33W | 78.0°C |
| HBM4 | 2.0TB/s | 2.46pJ、メーカー発表の比率で見積もり[37] | 39W | 87.1°C |
| HBM4E | 4.0TB/s | 2.05pJ、メーカー発表の比率で見積もり[13] | 66W | 112.0°C |
| HBM5級 | 約4TB/s | 予測値[38] | 100W | 144.8°C |

HBM3Eは11×11mmの場所で、残りはHBM4の大きさで計算した。公開されたHBM5の規格は見つからず、表の値はKAISTの予測だ。

DRAMの一般的な上限85°Cに合わせると、スタックあたり37.1Wまで使える。同じ電力で、HBM4は1.88TB/s、HBM4Eは2.26TB/sになる。縁まで冷やせば(47.0W)、HBM4Eは2.87TB/sだ。

**だからHBM4Eを選ぶが、最高速度の約56%だけを使う。** 同じ熱でより多くのデータを送れ、カスタムのベースダイもこの世代から始まる[39]。SKハイニックスは8層32GB品の量産を始めた[13]。9個なら288GB、約20TB/sだ。**言い換えると、この構造では最新のHBMを最高速度で使えない。** この提案のいちばん大きな弱点だ。

### D.2 最初から設計するなら

標準のHBMはGPUの横に置くために設計された。演算層の下に敷くメモリを新しく設計するなら、こう変える。

- **薄く：** 12層の代わりに4~8層、厚さは約0.3mm
- **ベースダイをなくし**、その機能をSRAM層へ移す
- **上へつなぐ：** 信号を底面ではなく、上面のハイブリッド接合から出す
- **縁も冷やす：** C節の枠を一緒に使う

| スタックあたり40Wのとき | HBM最高 |
|---|---|
| 標準のスタック | 87.8°C |
| 標準のスタック + 枠 | 79.8°C |
| 薄い専用メモリ | 81.1°C |
| **薄い専用メモリ + 枠** | **67.7°C** |
| 上の構成 + 中央の銅の柱 | 69.9°C |

85°Cの範囲で使える電力は37Wから80Wへ、2倍に増える。中央に銅の柱を入れる案は、メモリの面積を減らすうえに、温度もかえって上がったので外した。

**欠点は大きい。** 市販の標準品がなく、DRAMメーカーとの共同開発が必要だ。層を減らせば容量も減る。積む前に不良品を選び出すのが難しく、温度が高いとDRAMをより頻繁にリフレッシュしなければならない。

**似た試みはすでにある。** サムスンのzHBMはDRAMをプロセッサの上に直接積み、1~4層という話が出ている[40][41]。マイクロンはvHBMを[42]、SKハイニックスはロジックの上に積む3D HBMを[43]準備していると報じられた。d-Matrixは演算チップを専用DRAMの上に載せる[48]。前の三つはDRAMが上にあり、MADANGはd-Matrixと同じくロジックが上にある。最初だとは主張しない。

## E. 大きさ

| 部品 | 基本案(小さなチップ8個) | 2+2 |
|---|---|---|
| 演算チップ | 11×11mm 8個、合計968mm² | 32.8×11mm 2個 + 11×11mm 2個、合計964mm² |
| SRAM層 | 18×18mm 4枚、合計1,296mm² | 同じ |
| HBM4E | 約12.8×11mm 9個、合計1,267mm² | 同じ |
| 積んだ部分の外形 | 約39.5×35mm | 同じ |
| 積んだ高さ(仮定) | 約1.05mm：HBM 0.775 + SRAM 0.1 + コア0.15 + 接合層 | 同じ |
| 下の基板(仮定) | インターポーザ約50×46mm、パッケージ約75×75mm | 同じ |
| 水冷ブロックを含む高さ(仮定) | 約10mm | 同じ |
| 接合する部品 | 21個 | 17個 |

SRAMは36×36mmで計算した。HBM4の大きさに合わせて広げると合計約1,380mm²になり、下の費用も少し増える。

## F. 費用

計算コード：[`product.py`](../model/product.py)

1個を作るのにかかる**部品と組立の費用**だ。販売価格ではなく、設計費とマスク費も含まない。300mmウェーハ1枚から、小さなチップは514個、長いチップは159個、SRAMは179枚取れる(不良を除く前)。

| 項目(ドル) | 低 | 中間 | 高 |
|---|---|---|---|
| 演算チップ | 496 | 580 | 714 |
| SRAM層 | 505 | 649 | 974 |
| HBM 288GB | 4,723 | 11,520 | 13,824 |
| 接合とパッケージング | 1,100 | 2,000 | 4,000 |
| 水冷ブロック | 150 | 300 | 600 |
| 電力部品、基板、試験 | 480 | 800 | 1,200 |
| 組立の失敗による損失 | 827 | 3,724 | 11,263 |
| **合計(小さなチップ8個)** | **8,282** | **19,573** | **32,575** |
| 合計(2+2) | 8,204 | 18,993 | 30,605 |

| 入力値 | 低 / 中間 / 高 | 根拠 |
|---|---|---|
| N2ウェーハ1枚 | 30,000 / 33,000 / 36,000ドル | 低い値は報道[49]、残りは仮定 |
| N5ウェーハ1枚 | 16,000 / 17,500 / 19,000ドル | 低い値は報道[49]、残りは仮定 |
| 欠陥(1cm²あたり) | 0.05 / 0.10 / 0.20 | 仮定 |
| HBM 1GBあたり | 16.4 / 40 / 48ドル | TrendForceによる2026年のHBM4と2027年のHBM4Eの見通し[51] |
| 部品1個の接合が成功する確率 | 99.5 / 99 / 98% | 仮定 |
| 接合、冷却、試験 | 上の表のとおり | 仮定 |

- **費用の大半はHBMだ。** 中間値で部品費の約73%を占める。比較として、NVIDIA B200の製造費を約6,400ドルとした推定がある[53]。ただし、そのころのHBMはずっと安かった。
- **組立の失敗は高くつく。** 一つでも接合に失敗すると、高価なHBMまで一緒に捨てることになる。コアとSRAMを先に接合して試験し、それからHBMと合わせれば、中間値は18,179ドルに下がる。
- **2+2はほぼ同じだ。** 約3%安く見えるが、上のように先に試験すると18,309ドルになり、利点は消える。

一度だけかかる費用は別だ。2nm級チップを最初から設計する費用は約7億2,500万ドルと推定されたことがある[52]。マスク1組はN3で約1,500万ドルで[50]、N2はもっと高いだろう。2+2では演算チップのマスクがもう1組必要になる。

## G. 性能と仮想の比較

計算コード：[`product.py`](../model/product.py)

### G.1 見積もりの方法

- **電力：** コア480W + SRAM 45W + 変換損失58W + 外部接続と余裕100W(仮定) + HBM 334W(37.1W × 9) = **1,017W**。変換損失と外部接続の熱は温度モデルに入れていない。
- **演算：** 公開された製品から、メモリを除いた1Wあたりの演算量(8ビット浮動小数点、FP8)を求めた。B200は5.1、Rubinは9.4、MI455Xは9.9TFLOPS/Wだ。後の二つの平均を私たちの電力に掛けると**6.6PFLOPS**になる。B200の水準にとどまるなら3.5PFLOPSだ。
- **帯域幅：** 2.26TB/s × 9 = **20.3TB/s**。

### G.2 数字の比較

2026年12月27日に確認した公開仕様だ。**私たちの行だけが机上の見積もりで、残りはメーカーが発表した最大値だ。** 両者の信頼度は同じではない。

| | メモリ | 帯域幅 | FP8演算 | 電力 | 1,000演算あたりのバイト数 |
|---|---|---|---|---|---|
| **MADANG(机上の見積もり)** | 288GB | 20.3TB/s | 6.6PF | 1,017W | 3.10 |
| NVIDIA B200[45] | 192GB | 8.0TB/s | 5.0PF | 1,200W | 1.60 |
| NVIDIA Rubin[44] | 288GB | 22.0TB/s | 17.5PF | 2,300W(分析メディアの報道[46]) | 1.26 |
| AMD MI455X[47] | 432GB | 23.3TB/s | 20.1PF | 2,500W | 1.16 |

| 1kWあたりにそろえると | 帯域幅 | FP8演算 |
|---|---|---|
| **MADANG(机上の見積もり)** | 20.0TB/s | 6.5PF |
| B200 | 6.7TB/s | 4.2PF |
| Rubin | 9.6TB/s | 7.6PF |
| MI455X | 9.3TB/s | 8.1PF |

演算チップの面積でも比べたかったが、RubinとMI455Xの正確な面積は公開されていない。Rubinのチップ2個が露光の限界いっぱい(858mm² × 2)だと仮定すると、1mm²あたり10.2TFLOPS、MADANGの968mm²は6.8TFLOPSだ。MADANGの制約になるのは面積ではなく電力だ。

### G.3 言語モデルを動かした場合

Llama 3.1 70B[54]を8ビットで動かすとする。重みは70.6GB、KVキャッシュ(会話の記憶)はトークンあたり2 × 80層 × 8 × 128 = 163,840バイトだ。1人が4,096トークンをためると0.67GBになる。**すべてのチップに同じように**、帯域幅は最大値の70%、演算は50%しか出ないと仮定した。

1ステップにかかる時間は、**メモリを読む時間と演算する時間のうち長いほう**だ。64人が同時に使うときのMADANGはこうなる。

- 読むデータ：70.6 + 64 × 0.67 ≈ 113.5GB。20.3TB/sの70%で読むと8.0ms
- 演算：64 × 2 × 706億 ≈ 9.0兆回。6.6PFLOPSの50%で2.8ms
- 長いほうの8.0msごとに64トークンが出るので、毎秒約8,000トークン

| 毎秒のトークン数 | 1人で生成 | 64人で生成 | 64人で生成、1kWあたり | 入力の処理 | 入力の処理、1kWあたり |
|---|---|---|---|---|---|
| **MADANG(机上の見積もり)** | 200 | 8,025 | 7,892 | 23,259 | 22,872 |
| B200 | 79 | 3,156 | 2,630 | 17,705 | 14,754 |
| Rubin | 216 | 8,680 | 3,774 | 61,969 | 26,943 |
| MI455X | 229 | 9,193 | 3,677 | 71,282 | 28,513 |

ほかのチップの数字も実測値ではなく、公開仕様を同じ式に入れた値だ。

### G.4 MADANGの不利な点

- **演算の総量は最新チップの約3分の1だ。** 長い入力の処理では、総量でも1kWあたりでもRubinとMI455Xに及ばない。
- **1kWあたりの生成速度で上に見えるが、確かな優位とは言えない。** 私たちの電力は机上の見積もりで、相手はチップ間の接続と余裕を含む最大値だ。
- **熱の余裕がない。** 上の数字は、HBMがちょうど85°Cになるときの値だ。余裕を持たせると、まず帯域幅が減る。
- **ソフトウェアも検証もない。** 実際の製品では、ここで性能に大きな差が出る。

だから、この構造に向いた用途は学習や長い入力の処理ではなく、**帯域幅が重要なトークン生成**だと考える。

## 出典

1~23番は[長い記事](madang-long.ja.md#出典)にある。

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

## ライセンス

文章、図、モデルのコードは[CC BY-NC 4.0](../LICENSE)。
