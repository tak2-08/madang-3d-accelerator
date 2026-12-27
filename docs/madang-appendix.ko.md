# MADANG 부록: 통신, 배치, 메모리, 비용, 성능

[긴 글](madang-long.ko.md) | [English](madang-appendix.en.md) | [中文](madang-appendix.zh.md) | **한국어** | [日本語](madang-appendix.ja.md)

긴 글에서 짧게 쓴 계산을 자세히 적었다. **모두 종이 위의 추정이다.** 실제 칩이나 정밀 시뮬레이션의 결과가 아니다. 표의 "출처"는 공개 자료에서 온 값, "가정"은 우리가 정한 값이다. 출처 번호 1~23은 [긴 글](madang-long.ko.md#출처)에, 24번부터는 이 글 끝에 있다.

## A. 코어 사이 통신

계산 코드: [`noc.py`](../model/noc.py)

![코어 사이의 두 길](../images/07-core-routes.png)

A(빨강)는 코어를 따라 고리를 도는 길, B(파랑)는 SRAM 층에서 기둥 아래를 건너는 길이다.

### A.1 거리

| 배치 | 평균 칸 수 |
|---|---|
| 꽉 찬 3×3, 코어 9개 | 72 ÷ 36 = 2.00 |
| 고리, 코어 8개 | 64 ÷ 28 = 2.29 |
| 고리 + 기둥 아래를 건너는 길 | 60 ÷ 28 = 2.14 |

칸 수만 보면 이득이 작다. 더 큰 차이는 **칩 경계를 몇 번 넘느냐**에서 나온다. 고리를 돌면 한 칸마다 칩을 갈아타지만, SRAM 조각 안에서는 갈아타지 않는다.

### A.2 넣은 값

| 항목 | 지연 | 에너지 | 근거 |
|---|---|---|---|
| 칩 안 배선 | 1mm에 0.10ns | 1mm에 0.10pJ/bit | 지연은 가정, 에너지는 출처[27] |
| 갈림길 회로 하나 | 1.0ns | 넣지 않음 | 가정 |
| 칩 경계 넘기 | 2.0ns | 0.25pJ/bit | 출처[25]의 목표값 |
| 위아래로 한 층 | 0.4ns | 0.05pJ/bit | 출처[20][26]에서 우리가 어림 |
| SRAM 읽기 | 3.6ns | 1.6pJ/bit | 지연은 출처[28], 에너지는 출처[27]에서 환산 |
| HBM 읽기 | 344ns | 3.44pJ/bit | 출처[29][30]. GPU에서 잰 전체 경로 |

### A.3 손으로 따라 하기

한 칸은 12mm이므로 배선 1.2ns와 갈림길 1.0ns를 더해 **2.2ns**다.

- **이웃 코어로 직접:** 2.2 + 경계 2.0 = 4.2ns
- **마주 보는 변의 코어, 고리를 돌면:** 4칸 × 4.2 = 16.8ns
- **마주 보는 변의 코어, 기둥 아래로:** 2칸 × 2.2 + 오르내리기 0.8 + 가운데에서 조각 사이 2.0 = 7.2ns

가운데에는 네 조각을 이어 줄 코어가 없다. 그래서 조각끼리 직접 잇는 회로를 따로 두어야 하고, 위의 2.0ns가 그 몫이다.

### A.4 결과

| 배치 | SRAM 층 통로 | 평균 | 최악 | 평균 에너지 |
|---|---|---|---|---|
| 작은 칩 8개 | 없음 | 9.60ns | 16.8ns | 3.31pJ/bit |
| **작은 칩 8개** | **있음** | **6.11ns** | **11.2ns** | **2.75pJ/bit** |
| 긴 칩 2 + 작은 칩 2 | 없음 | 7.31ns | 12.8ns | 3.03pJ/bit |
| 긴 칩 2 + 작은 칩 2 | 있음 | 5.71ns | 10.4ns | 2.70pJ/bit |

막힘이 없을 때 신호 하나가 가는 시간이다. 실제 제품에서는 더 길다. 예를 들어 칩렛 아래층에 통신망을 둔 연구 칩 INTACT는 이웃 칩렛까지 7.2ns, 25mm를 건너는 데 15.2ns가 걸렸다[24]. 그래서 절대값보다 **차이의 방향**을 보는 편이 맞다.

### A.5 길이 짧아지는 것과 오가는 횟수가 주는 것

SRAM 층의 효과는 두 가지이고, 서로 다르다.

1. **길이 짧아진다.** 위의 표가 이것이다.
2. **HBM에 덜 간다.** 여덟 코어가 같은 데이터를 쓸 때 HBM에서 여덟 번 읽으면 1비트에 27.5pJ다. 한 번 읽어 SRAM에 두고 나눠 주면 15.4pJ로 약 44% 줄어든다. 기다리는 시간도 344ns 대신 수 ns에서 십여 ns다.

| 작업 | 도움 |
|---|---|
| 같은 가중치를 여러 코어에 뿌리기 | 크다. 한 번 읽고 나눠 준다 |
| 코어들의 부분 결과 더하기(all-reduce) | 크다. 대형 언어 모델은 토큰마다, 층마다 두 번 한다[31] |
| 여러 코어가 KV 캐시 함께 읽기 | 있다. 다만 SRAM에 들어가는 만큼만 |
| 코어마다 다른 데이터를 HBM에서 길게 읽기 | 거의 없다. HBM 대역폭이 정한다 |
| 이웃 코어끼리 작은 신호 | 없거나 손해다. 아래를 보라 |

### A.6 한계

- **SRAM도 느린 구간이 있다.** 이웃 코어에 보낼 때 직접 연결은 4.2ns인데, SRAM에 쓰고 다시 읽으면 10.2ns다. 그래서 **이웃 코어 사이의 직접 연결은 남겨 둔다.**
- **몰리면 느려진다.** 여러 코어가 같은 SRAM 구역이나 가운데 통로를 쓰면 줄을 서야 한다. 이 계산에는 없다.
- **데이터 일치를 맞춰야 한다.** 하드웨어로 맞추면 회로와 신호가 늘고, 소프트웨어로 맞추면 컴파일러가 할 일이 는다.
- **용량은 약 1.1GB로 어림했다.** AMD V-Cache의 밀도[26]에 면적의 절반만 쓴다고 가정한 값이다. 70B 모델의 가중치(약 71GB)는 들어가지 않는다.
- **통신망도 열을 낸다.** 가운데 통로는 냉각이 가장 좋은 기둥 아래라 자리는 좋다.

정리하면 SRAM 층은 지연을 **줄이지만 없애지는 못한다.**

## B. 긴 칩 2개와 작은 칩 2개

계산 코드: [`layout22.py`](../model/layout22.py), [`variants.py`](../model/variants.py)

![긴 칩 2개와 작은 칩 2개로 만든 고리](../images/08-variant-2plus2.png)

코어 3개를 한 줄로 이은 긴 칩(12번) 둘과 작은 칩(13번) 둘로 같은 고리를 만든다. 긴 변은 최대 33mm로 잡았다. 노광 장비가 한 번에 찍는 넓이가 26×33mm이기 때문이다[34]. 자르는 여유를 빼고 긴 칩을 **32.8×11mm(361mm²)**, 작은 칩을 11×11mm(121mm²)로 계산했다.

### B.1 칩 수율

수율은 e<sup>−결함 밀도 × 넓이</sup>로 어림한다. 결함이 1cm²에 0.1개라면 작은 칩은 e<sup>−0.121</sup> = 88.6%, 긴 칩은 e<sup>−0.361</sup> = 69.7%다.

| 결함(1cm²당) | 작은 칩 | 긴 칩 | 긴 칩, 코어 2개 이상 정상 | 한 벌에 드는 실리콘(8개 / 2+2 / 2+2에서 불량 코어를 꺼 쓸 때) |
|---|---|---|---|---|
| 0.05 | 94.1% | 83.5% | 99.0% | 1,028 / 1,121 / 986mm² |
| 0.10 | 88.6% | 69.7% | 96.4% | 1,093 / 1,308 / 1,021mm² |
| 0.20 | 78.5% | 48.6% | 88.2% | 1,233 / 1,793 / 1,126mm² |

칩이 커지면 수율은 **떨어진다.** 5nm 공정의 결함 밀도로는 0.11이 쓰인 적이 있다[32]. 다만 긴 칩에서 코어 하나가 불량일 때 그것을 끄고 하위 제품으로 쓸 수 있다면 순서가 뒤집힌다. AMD도 연산 칩의 40개 유닛 가운데 38개만 켠다[35].

### B.2 조립 수율

붙이는 부품이 21개에서 17개로 준다. 하나에 99%라면 0.99<sup>21</sup> = 81.0%, 0.99<sup>17</sup> = 84.3%다. 다만 한 번에 붙이는 면이 넓을수록 실패도 늘 수 있어[33], 긴 칩에도 똑같이 99%를 준 것은 후한 가정이다.

### B.3 통신, 열, 힘

- **통신:** 칩 경계가 8곳에서 4곳으로 준다. SRAM 층 통로가 없으면 평균 지연이 24% 짧다(9.60에서 7.31ns). 통로가 있으면 차이는 약 7%로 줄어든다(6.11에서 5.71ns).
- **열:** 거의 같다. 같은 HBM 위에서 최고 온도가 68.4°C로, 작은 칩 8개의 67.3°C와 비슷하다.
- **휨:** 길고 얇은 칩은 더 잘 휘고, 재료마다 늘어나는 정도가 달라 끝부분의 접합이 더 큰 힘을 받는다. 계산하지는 않았다.
- **전력:** 긴 칩은 긴 변 전체가 바깥에 닿아 옆면 급전에 잘 맞는다.
- **마스크:** 칩이 두 종류라 마스크도 두 벌이다. 작은 칩을 입출력이나 제어용으로 바꾸면 그 비용에 뜻이 생기지만 연산 칸 둘을 잃는다.
- **SRAM 층:** 지금의 네 조각을 그대로 쓸 수 있다.
- **차세대 장비:** High-NA EUV는 한 번에 찍는 넓이가 절반(26×16.5mm)이라 긴 칩이 들어가지 않는다[34].

크기를 똑같이 맞춰 봐도(길이 32.8mm, 칩 간격 1mm) 결론은 비슷하다. 작은 칩 8개는 113mm²씩 모두 903mm²에 수율 89.3%이고, 2+2는 964mm²로 연산 넓이가 7% 넓다.

### B.4 판단

| 목표 | 어울리는 배치 |
|---|---|
| 칩 수율, 한 종류의 마스크, 차세대 노광 장비 | 작은 칩 8개 |
| SRAM 층에 통신망을 두지 않는 단순한 설계 | 2+2 |
| 조립 단계를 줄이기, 불량 코어를 끄고 하위 제품으로 팔기 | 2+2 |

**기본안은 작은 칩 8개로 둔다.** SRAM 층 통로가 있으면 2+2의 지연 이득이 작아지고, 비용도 거의 같기 때문이다(F절).

## C. 코어 밖으로 나온 가장자리

계산 코드: [`variants.py`](../model/variants.py), [`power.py`](../model/power.py)

![가장자리까지 내려온 냉각 블록](../images/09-ledge-rim.png)

HBM4급 스택은 약 12.8×11mm로[37] 코어 칩보다 한쪽이 넓다. 그대로 깔면 아래층이 약 39.5×35mm가 되어, 두 변에서는 코어 밖으로 약 2.2mm, 나머지 두 변에서는 약 1.1mm 나온다. 이 자리에 냉각 블록의 테두리(14번)를 내려 SRAM에 닿게 해 보았다. HBM은 스택당 20W다.

| 경우 | HBM 최고 | 닿는 넓이 |
|---|---|---|
| 작은 칩 8개, 테두리 없음 | 68.8°C | 0 |
| **작은 칩 8개, 넓은 두 변** | **65.1°C** | 140mm² |
| 2+2, 테두리 없음 | 69.4°C | 0 |
| 2+2, 넓은 두 변 | 66.0°C | 140mm² |
| 2+2, 좁은 두 변 | 68.8°C | 59mm² |
| 2+2, 네 변 모두 | 64.4°C | 193mm² |

**넓은 두 변은 쓸모가 있고, 좁은 두 변은 거의 없다.** 넓은 두 변만으로 3.7°C 내려간다. 85°C를 지키면서 쓸 수 있는 메모리 전력으로 바꾸면 스택당 37.1W에서 47.0W로 27% 는다.

전력을 나머지 두 변으로만 넣으면 전압 강하는 어떻게 될까?

| 전압 | 네 변에서 | 두 변에서 |
|---|---|---|
| 0.75V | 58.7mV(7.8%) | 142mV(19.0%) |
| 6V | 7.34mV(0.12%) | 17.8mV(0.30%) |

6V로 받으면 두 변만 써도 문제가 작다. 그래서 가장 나은 쓰임은 **넓은 두 변은 냉각, 나머지 두 변은 전력**이다.

- **변환기는 가장자리에 두지 않는 편이 낫다.** 거기서 0.75V로 낮추면 위 표처럼 8~19%를 잃는다. 마지막 변환기는 코어 바로 아래에 두고, 가장자리에는 고전압 기둥과 축전기를 둔다. 필요한 넓이는 700A를 1mm²당 10A[36]로 나눈 약 70mm²다.
- **그 밖의 쓰임:** 외부 신호 회로, 시험용 접점, 냉각 블록의 물막이와 받침.

## D. HBM 세대와 우리만의 메모리

### D.1 세대 고르기

스택을 최고 속도로 돌릴 때의 전력을 모형에 넣었다. 전력은 대역폭 × 1비트당 에너지 × 8이다. HBM4E라면 4.0TB/s × 2.05pJ × 8 ≈ 66W다.

| 세대 | 스택당 대역폭 | 1비트당 에너지 | 스택당 전력 | HBM 최고 |
|---|---|---|---|---|
| HBM3E | 1.2TB/s | 3.44pJ, 출처[30] | 33W | 78.0°C |
| HBM4 | 2.0TB/s | 2.46pJ, 제조사 비율로 어림[37] | 39W | 87.1°C |
| HBM4E | 4.0TB/s | 2.05pJ, 제조사 비율로 어림[13] | 66W | 112.0°C |
| HBM5급 | 약 4TB/s | 전망치[38] | 100W | 144.8°C |

HBM3E는 11×11mm 자리에, 나머지는 HBM4 크기로 계산했다. HBM5의 규격은 아직 공개된 것을 찾지 못했고, 표의 값은 KAIST의 전망이다.

D램의 일반 한계인 85°C에 맞추면 스택당 37.1W까지 쓸 수 있다. 같은 전력으로 HBM4는 1.88TB/s, HBM4E는 2.26TB/s를 낸다. 가장자리까지 식히면(47.0W) HBM4E는 2.87TB/s다.

**그래서 HBM4E를 고른다. 단, 최고 속도의 약 56%로 눌러 쓴다.** 같은 열로 더 많은 데이터를 보내고, 베이스 다이를 주문에 맞추는 길도 이 세대부터 열린다[39]. SK하이닉스는 8단 32GB 제품의 양산을 시작했다[13]. 9개면 288GB, 약 20TB/s다. **반대로 말하면, 이 구조는 최신 HBM을 최고 속도로 쓰지 못한다.** 이 글에서 가장 큰 약점이다.

### D.2 처음부터 새로 만든다면

표준 HBM은 GPU 옆에 놓으려고 만든 부품이다. 연산 층 아래에 깔 메모리를 새로 만든다면 이렇게 바꾸겠다.

- **얇게:** 12단 대신 4~8단, 두께 약 0.3mm
- **베이스 다이를 없애고** 그 기능을 SRAM 층으로 옮긴다
- **위로 연결:** 신호가 바닥이 아니라 윗면의 하이브리드 본딩으로 나간다
- **가장자리도 냉각:** C절의 테두리를 함께 쓴다

| 스택당 40W일 때 | HBM 최고 |
|---|---|
| 표준 스택 | 87.8°C |
| 표준 스택 + 테두리 | 79.8°C |
| 얇은 전용 메모리 | 81.1°C |
| **얇은 전용 메모리 + 테두리** | **67.7°C** |
| 위 구성 + 가운데 구리 기둥 | 69.9°C |

85°C까지 쓸 수 있는 전력은 37W에서 80W로 두 배가 된다. 가운데에 구리 기둥을 박는 안은 메모리 자리만 잃고 오히려 나빠져서 뺐다.

**치르는 값은 크다.** 살 수 있는 표준 부품이 없고, D램 회사가 함께 만들어야 한다. 단수를 줄이면 용량도 준다. 쌓기 전에 불량을 가려내기 어렵고, 온도가 높으면 D램을 더 자주 새로 써 줘야 한다.

**비슷한 시도도 이미 있다.** 삼성 zHBM은 D램을 프로세서 위에 바로 쌓고 1~4단을 이야기한다[40][41]. 마이크론은 vHBM[42]을, SK하이닉스도 로직 위에 쌓는 3D HBM[43]을 준비한다고 보도되었다. d-Matrix는 연산 칩을 전용 D램 위에 올렸다[48]. 앞의 셋은 D램이 위에 있고, MADANG은 d-Matrix처럼 로직이 위에 있다. 우리가 처음이라고 주장하지 않는다.

## E. 크기

| 부품 | 기본안(작은 칩 8개) | 2+2 |
|---|---|---|
| 연산 칩 | 11×11mm 8개, 합계 968mm² | 32.8×11mm 2개 + 11×11mm 2개, 합계 964mm² |
| SRAM 층 | 18×18mm 4조각, 합계 1,296mm² | 같음 |
| HBM4E | 약 12.8×11mm 9개, 합계 1,267mm² | 같음 |
| 쌓은 전체 넓이 | 약 39.5×35mm | 같음 |
| 쌓은 높이(가정) | 약 1.05mm: HBM 0.775 + SRAM 0.1 + 코어 0.15 + 접합 | 같음 |
| 아래 기판(가정) | 인터포저 약 50×46mm, 패키지 약 75×75mm | 같음 |
| 수랭 블록까지 높이(가정) | 약 10mm | 같음 |
| 붙이는 부품 | 21개 | 17개 |

SRAM 조각은 36×36mm 기준이다. HBM4 크기에 맞춰 늘리면 합계가 약 1,380mm²가 되고, 아래 비용도 조금 오른다.

## F. 비용

계산 코드: [`product.py`](../model/product.py)

한 개를 만드는 데 드는 **부품과 조립 비용**이다. 판매 가격이 아니고 설계비와 마스크비는 뺐다. 300mm 웨이퍼 한 장에서 작은 칩은 514개, 긴 칩은 159개, SRAM 조각은 179개 나온다.

| 항목(달러) | 낮게 | 중간 | 높게 |
|---|---|---|---|
| 연산 칩 | 496 | 580 | 714 |
| SRAM 층 | 505 | 649 | 974 |
| HBM 288GB | 4,723 | 11,520 | 13,824 |
| 접합과 패키지 | 1,100 | 2,000 | 4,000 |
| 수랭 블록 | 150 | 300 | 600 |
| 전력 부품, 기판, 시험 | 480 | 800 | 1,200 |
| 조립 실패 몫 | 827 | 3,724 | 11,263 |
| **합계(작은 칩 8개)** | **8,282** | **19,573** | **32,575** |
| 합계(2+2) | 8,204 | 18,993 | 30,605 |

| 넣은 값 | 낮게 / 중간 / 높게 | 근거 |
|---|---|---|
| N2 웨이퍼 한 장 | 3만 / 3.3만 / 3.6만 달러 | 낮은 값은 보도[49], 나머지는 가정 |
| N5 웨이퍼 한 장 | 1.6만 / 1.75만 / 1.9만 달러 | 낮은 값은 보도[49], 나머지는 가정 |
| 결함(1cm²당) | 0.05 / 0.10 / 0.20 | 가정 |
| HBM 1GB | 16.4 / 40 / 48달러 | TrendForce의 2026년 HBM4, 2027년 HBM4E 전망[51] |
| 부품 하나를 붙이는 성공률 | 99.5 / 99 / 98% | 가정 |
| 접합, 냉각, 시험 | 표와 같음 | 가정 |

- **돈의 대부분은 HBM이다.** 중간값에서 부품값의 약 73%다. 비교하자면 NVIDIA B200의 제조 원가는 약 6,400달러로 추정된 바 있다[53]. 다만 HBM 값이 훨씬 쌀 때의 추정이다.
- **조립 실패가 비싸다.** 하나를 잘못 붙이면 비싼 HBM까지 버린다. 코어와 SRAM을 먼저 붙여 시험한 뒤 HBM과 합치면 중간값이 18,179달러로 준다.
- **2+2는 거의 같다.** 약 3% 싸 보이지만, 위처럼 먼저 시험하면 18,309달러로 차이가 사라진다.

한 번만 드는 돈은 따로다. 2nm급 칩을 처음부터 설계하는 비용은 약 7억 2,500만 달러로 추정된 적이 있다[52]. 마스크 한 벌은 N3에서 약 1,500만 달러이고[50] N2는 더 비쌀 것이다. 2+2는 연산 칩 마스크가 한 벌 더 필요하다.

## G. 성능과 가상 비교

계산 코드: [`product.py`](../model/product.py)

### G.1 어떻게 어림했나

- **전력:** 코어 480W + SRAM 45W + 변환 손실 58W + 외부 연결과 여유 100W(가정) + HBM 334W(37.1W × 9) = **1,017W**. 변환 손실과 외부 연결의 열은 온도 모형에 넣지 않았다.
- **연산:** 메모리를 뺀 전력 1W당 연산량을 공개 제품에서 구했다(8비트 부동소수점, FP8). B200 5.1, Rubin 9.4, MI455X 9.9TFLOPS/W다. 뒤의 두 값 평균을 우리 전력에 곱하면 **6.6PFLOPS**다. B200 수준이라면 3.5PFLOPS에 그친다.
- **대역폭:** 2.26TB/s × 9 = **20.3TB/s**.

### G.2 숫자 비교

2026년 12월 27일에 확인한 공개 사양이다. **우리 줄만 종이 추정이고, 나머지는 제조사가 밝힌 최고값이다.** 같은 자격의 비교가 아니다.

| | 메모리 | 대역폭 | FP8 연산 | 전력 | 연산 1,000번당 바이트 |
|---|---|---|---|---|---|
| **MADANG(종이 추정)** | 288GB | 20.3TB/s | 6.6PF | 1,017W | 3.10 |
| NVIDIA B200[45] | 192GB | 8.0TB/s | 5.0PF | 1,200W | 1.60 |
| NVIDIA Rubin[44] | 288GB | 22.0TB/s | 17.5PF | 2,300W(분석 매체 보도[46]) | 1.26 |
| AMD MI455X[47] | 432GB | 23.3TB/s | 20.1PF | 2,500W | 1.16 |

| 1kW로 맞추면 | 대역폭 | FP8 연산 |
|---|---|---|
| **MADANG(종이 추정)** | 20.0TB/s | 6.5PF |
| B200 | 6.7TB/s | 4.2PF |
| Rubin | 9.6TB/s | 7.6PF |
| MI455X | 9.3TB/s | 8.1PF |

연산 칩 넓이로도 맞춰 보고 싶었지만 Rubin과 MI455X의 정확한 넓이는 공개되지 않았다. Rubin의 두 칩이 노광 한계를 꽉 채운다고 보면(858mm² × 2) 1mm²당 10.2TFLOPS, MADANG은 968mm²에 6.8TFLOPS다. 넓이가 아니라 전력이 우리를 제한한다.

### G.3 언어 모델을 돌린다면

Llama 3.1 70B를 8비트로 돌린다고 하자[54]. 가중치는 70.6GB이고, 대화 기억(KV)은 토큰 하나에 2 × 80층 × 8 × 128 = 163,840바이트다. 한 사람이 4,096토큰을 쌓아 두면 0.67GB다. 대역폭은 최고값의 70%, 연산은 50%만 나온다고 **모든 칩에 똑같이** 가정했다.

한 단계의 시간은 **메모리를 읽는 시간과 계산하는 시간 가운데 긴 쪽**이다. 64명이 동시에 쓸 때 MADANG은 다음과 같다.

- 읽을 데이터: 70.6 + 64 × 0.67 ≈ 113.5GB. 20.3TB/s의 70%로 읽으면 8.0ms
- 계산: 64 × 2 × 706억 ≈ 9.0조 번. 6.6PFLOPS의 50%로 하면 2.8ms
- 긴 쪽은 8.0ms이고 그동안 64토큰이 나오므로 1초에 약 8,000토큰

| 초당 토큰 | 1명 생성 | 64명 생성 | 64명 생성, 1kW당 | 입력 읽기 | 입력 읽기, 1kW당 |
|---|---|---|---|---|---|
| **MADANG(종이 추정)** | 200 | 8,025 | 7,892 | 23,259 | 22,872 |
| B200 | 79 | 3,156 | 2,630 | 17,705 | 14,754 |
| Rubin | 216 | 8,680 | 3,774 | 61,969 | 26,943 |
| MI455X | 229 | 9,193 | 3,677 | 71,282 | 28,513 |

다른 칩의 숫자도 실제 측정값이 아니라 같은 공식에 공개 사양을 넣은 값이다.

### G.4 우리에게 불리한 점

- **총연산은 최신 칩의 3분의 1 수준이다.** 긴 입력을 읽는 일에서는 총량도, 1kW당도 Rubin과 MI455X에 진다.
- **1kW당 생성에서 앞서 보이는 것은 믿을 만한 승리가 아니다.** 우리 전력은 종이 추정이고, 상대의 전력은 칩 사이 연결과 여유까지 넣은 최대값이다.
- **열 여유가 없다.** 위 숫자는 HBM이 정확히 85°C일 때다. 여유를 두면 대역폭부터 줄어든다.
- **소프트웨어와 검증이 없다.** 실제 제품의 성능은 여기서 크게 갈린다.

그래서 이 구조가 노려 볼 자리는 학습이나 긴 입력 처리가 아니라, **대역폭이 중요한 토큰 생성**이라고 본다.

## 출처

1~23번은 [긴 글](madang-long.ko.md#출처)에 있다.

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

## 라이선스

글, 그림, 모형 코드는 [CC BY-NC 4.0](../LICENSE)이다.
