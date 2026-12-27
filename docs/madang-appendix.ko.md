# MADANG 부록: 통신, 배치, 메모리, 비용, 성능

[긴 글](madang-long.ko.md) | [English](madang-appendix.en.md) | [中文](madang-appendix.zh.md) | **한국어** | [日本語](madang-appendix.ja.md)

긴 글에서 짧게 다룬 계산을 자세히 정리했다. **모두 계산으로 얻은 추정치다.** 실제 칩이나 정밀 시뮬레이션의 결과가 아니다. 표의 "출처"는 공개 자료에서 온 값, "가정"은 우리가 정한 값이다. 출처 번호 1~23은 [긴 글](madang-long.ko.md#출처)에, 24번부터는 이 글 끝에 있다.

## A. 코어 사이 통신

계산 코드: [`noc.py`](../model/noc.py)

![코어 사이의 두 경로](../images/07-core-routes.png)

A(빨강)는 코어를 따라 고리를 도는 경로, B(파랑)는 SRAM 층에서 기둥 아래를 지나는 경로다.

### A.1 거리

| 배치 | 평균 칸 수 |
|---|---|
| 꽉 찬 3×3, 코어 9개 | 72 ÷ 36 = 2.00 |
| 고리, 코어 8개 | 64 ÷ 28 = 2.29 |
| 고리 + 기둥 아래를 지나는 경로 | 60 ÷ 28 = 2.14 |

칸 수만 보면 이득이 작다. 더 큰 차이는 **칩 경계를 몇 번 넘느냐**에서 생긴다. 고리를 돌면 한 칸마다 칩 경계를 넘지만, SRAM 조각 안에서는 넘지 않는다.

### A.2 넣은 값

| 항목 | 지연 | 에너지 | 근거 |
|---|---|---|---|
| 칩 안 배선 | 1mm에 0.10ns | 1mm에 0.10pJ/bit | 지연은 가정, 에너지는 출처[27] |
| 라우터 하나 | 1.0ns | 계산에서 제외 | 가정 |
| 칩 경계 넘기 | 2.0ns | 0.25pJ/bit | 출처[25]의 목표값 |
| 위아래로 한 층 | 0.4ns | 0.05pJ/bit | 출처[20][26]를 바탕으로 추정 |
| SRAM 읽기 | 3.6ns | 1.6pJ/bit | 지연은 출처[28], 에너지는 출처[27]에서 환산 |
| HBM 읽기 | 344ns | 3.44pJ/bit | 출처[29][30]. GPU에서 측정한 전체 경로 |

### A.3 손으로 따라 하기

한 칸은 12mm이므로 배선 1.2ns와 라우터 1.0ns를 더해 **2.2ns**다.

- **이웃 코어와 직접 연결:** 2.2 + 경계 2.0 = 4.2ns
- **마주 보는 변의 코어, 고리를 돌면:** 4칸 × 4.2 = 16.8ns
- **마주 보는 변의 코어, 기둥 아래로:** 2칸 × 2.2 + 오르내리기 0.8 + 가운데에서 조각 사이 2.0 = 7.2ns

가운데에는 네 조각을 이어 줄 코어가 없다. 그래서 조각끼리 직접 잇는 회로를 따로 두어야 하며, 위의 2.0ns가 이 회로에서 걸리는 시간이다.

### A.4 결과

| 배치 | SRAM 층 통로 | 평균 | 최악 | 평균 에너지 |
|---|---|---|---|---|
| 작은 칩 8개 | 없음 | 9.60ns | 16.8ns | 3.31pJ/bit |
| **작은 칩 8개** | **있음** | **6.11ns** | **11.2ns** | **2.75pJ/bit** |
| 긴 칩 2 + 작은 칩 2 | 없음 | 7.31ns | 12.8ns | 3.03pJ/bit |
| 긴 칩 2 + 작은 칩 2 | 있음 | 5.71ns | 10.4ns | 2.70pJ/bit |

신호가 몰리지 않을 때 신호 하나가 도착하는 데 걸리는 시간이다. 실제 제품에서는 더 오래 걸린다. 예를 들어 칩렛 아래층에 통신망을 둔 연구 칩 INTACT는 이웃 칩렛까지 7.2ns, 25mm를 건너는 데 15.2ns가 걸렸다[24]. 그래서 절대값보다 **어느 쪽이 더 짧은지**를 보는 편이 맞다.

### A.5 경로가 짧아지는 효과와 HBM 접근이 줄어드는 효과

SRAM 층의 효과는 두 가지이고, 서로 다르다.

1. **경로가 짧아진다.** 위의 표가 이 효과를 보여 준다.
2. **HBM 접근이 줄어든다.** 여덟 코어가 같은 데이터를 쓸 때 HBM에서 여덟 번 읽으면 1비트에 27.5pJ가 든다. 한 번만 읽어 SRAM에 두고 나눠 주면 15.4pJ로 약 44% 줄어든다. 기다리는 시간도 344ns에서 수 ns~십여 ns로 짧아진다.

| 작업 | 효과 |
|---|---|
| 같은 가중치를 여러 코어에 뿌리기 | 크다. 한 번만 읽고 나눠 주면 된다 |
| 코어들의 부분 결과 더하기(all-reduce) | 크다. 대형 언어 모델은 토큰마다, 층마다 두 번씩 한다[31] |
| 여러 코어가 KV 캐시 함께 읽기 | 있다. 다만 SRAM 용량 안에서만 가능하다 |
| 코어마다 다른 데이터를 HBM에서 길게 읽기 | 거의 없다. HBM 대역폭이 속도를 결정한다 |
| 이웃 코어끼리 작은 신호 주고받기 | SRAM 층의 배선만 지나면 조금 빨라지고, SRAM에 저장했다 읽으면 느려진다(A.6 참고) |

### A.6 한계

- **SRAM을 거치면 더 느린 경우가 있다.** 이웃 코어에 보낼 때 직접 연결하면 4.2ns가 걸리지만, SRAM에 쓰고 다시 읽으면 10.2ns가 걸린다.
- **저장하지 않고 지나가기만 하면 직접 연결보다 빠르다.** SRAM 층의 배선만 쓰면 2.2 + 내려갔다 올라오는 0.8 = 3.0ns다. 위의 평균 6.11ns도 이 값으로 계산했다. 따라서 속도 때문에 직접 연결이 필요한 것은 아니다. 그래도 통신량을 나누고 한쪽이 고장 났을 때 대신 쓸 수 있도록 직접 연결을 남겨 두는 편이 좋다고 본다. 이 계산에는 혼잡이 들어 있지 않아 그 효과는 구하지 못했다.
- **요청이 몰리면 느려진다.** 여러 코어가 같은 SRAM 구역이나 가운데 통로를 동시에 쓰면 차례를 기다려야 한다. 이 계산에는 넣지 않았다.
- **데이터 일관성을 유지해야 한다.** 하드웨어로 처리하면 회로와 신호가 늘고, 소프트웨어로 처리하면 컴파일러가 할 일이 늘어난다.
- **용량은 약 1.1GB로 추정했다.** AMD V-Cache의 밀도[26]를 적용하고 면적의 절반만 쓴다고 가정한 값이며, 전력 기둥이 닿는 선반은 뺐다. 70B 모델의 가중치(약 71GB)는 들어가지 않는다.
- **통신망도 열을 낸다.** 다만 가운데 통로는 냉각이 가장 잘되는 기둥 아래에 있어 위치는 유리하다.

정리하면 SRAM 층은 지연을 **줄여 주지만 없애지는 못한다.**

## B. 긴 칩 2개와 작은 칩 2개

계산 코드: [`layout22.py`](../model/layout22.py), [`variants.py`](../model/variants.py)

![긴 칩 2개와 작은 칩 2개로 만든 고리](../images/08-variant-2plus2.png)

코어 3개를 한 줄로 이은 긴 칩(12번) 둘과 작은 칩(13번) 둘로 같은 고리를 만든다. 긴 변은 최대 33mm로 정했다. 노광 장비가 한 번에 찍을 수 있는 크기가 26×33mm이기 때문이다[34]. 웨이퍼를 자를 때 필요한 여유를 빼고 긴 칩을 **32.8×11mm(361mm²)**, 작은 칩을 11×11mm(121mm²)로 계산했다.

### B.1 칩 수율

수율은 e<sup>−결함 밀도 × 면적</sup>으로 추정한다. 결함이 1cm²에 0.1개라면 작은 칩은 e<sup>−0.121</sup> = 88.6%, 긴 칩은 e<sup>−0.361</sup> = 69.7%다.

| 결함(1cm²당) | 작은 칩 | 긴 칩 | 긴 칩, 코어 2개 이상 정상 | 한 세트에 필요한 실리콘(8개 / 2+2 / 불량 코어를 끄고 쓰는 2+2) |
|---|---|---|---|---|
| 0.05 | 94.1% | 83.5% | 99.0% | 1,028 / 1,121 / 986mm² |
| 0.10 | 88.6% | 69.7% | 96.4% | 1,093 / 1,308 / 1,021mm² |
| 0.20 | 78.5% | 48.6% | 88.2% | 1,233 / 1,793 / 1,126mm² |

칩이 커지면 수율은 **떨어진다.** 5nm 공정의 결함 밀도로는 0.11이 쓰인 적이 있다[32]. 다만 긴 칩에서 불량 코어 하나를 끄고 하위 제품으로 쓸 수 있다면 2+2가 더 유리해진다. AMD도 연산 칩의 40개 유닛 가운데 38개만 켠다[35].

### B.2 조립 수율

붙이는 부품이 21개에서 17개로 줄어든다. 부품당 성공률이 99%라면 0.99<sup>21</sup> = 81.0%, 0.99<sup>17</sup> = 84.3%다. 다만 한 번에 붙이는 면적이 넓을수록 실패도 늘어날 수 있으므로[33], 긴 칩에도 똑같이 99%를 적용한 것은 낙관적인 가정이다.

### B.3 통신, 열, 기계적 응력

- **통신:** 칩 경계가 8곳에서 4곳으로 줄어든다. SRAM 층 통로가 없으면 평균 지연이 24% 짧다(9.60에서 7.31ns). 통로가 있으면 차이는 약 7%로 줄어든다(6.11에서 5.71ns).
- **열:** 거의 같다. 같은 HBM 위에서 최고 온도가 68.4°C로, 작은 칩 8개의 67.3°C와 비슷하다.
- **휨:** 길고 얇은 칩은 더 잘 휜다. 또 재료마다 열팽창 정도가 달라 끝부분의 접합이 더 큰 힘을 받는다. 이 부분은 계산하지 않았다.
- **전력:** 긴 칩은 긴 변 전체가 바깥에 닿아 옆면 급전에 잘 맞는다.
- **마스크:** 칩이 두 종류여서 마스크도 두 벌이 필요하다. 작은 칩을 입출력이나 제어용으로 바꾸면 추가 비용을 들일 이유가 생기지만, 연산 칸 두 개를 잃는다.
- **SRAM 층:** 지금의 네 조각을 그대로 쓸 수 있다.
- **차세대 장비:** High-NA EUV는 한 번에 찍을 수 있는 면적이 절반(26×16.5mm)이어서 긴 칩이 들어가지 않는다[34].

크기를 똑같이 맞춰 봐도(길이 32.8mm, 칩 간격 1mm) 결론은 비슷하다. 작은 칩 8개는 113mm²씩 모두 903mm²이고 수율은 89.3%다. 2+2는 964mm²로 연산 면적이 7% 넓다.

### B.4 결론

| 목표 | 어울리는 배치 |
|---|---|
| 높은 칩 수율, 한 종류의 마스크, 차세대 노광 장비 사용 | 작은 칩 8개 |
| SRAM 층에 통신망을 두지 않는 단순한 설계 | 2+2 |
| 조립 단계 축소, 불량 코어를 끄고 하위 제품으로 판매 | 2+2 |

**기본안은 작은 칩 8개로 유지한다.** SRAM 층 통로가 있으면 2+2의 지연 이득이 작아지고, 비용도 거의 같기 때문이다(F절).

## C. 코어 밖으로 나온 가장자리

계산 코드: [`variants.py`](../model/variants.py), [`power.py`](../model/power.py)

![가장자리까지 내려온 냉각 블록](../images/09-ledge-rim.png)

HBM4급 스택은 약 12.8×11mm로[37] 코어 칩보다 한쪽이 넓다. 그대로 배치하면 아래층이 약 39.5×35mm가 되어, 두 변에서 코어 밖으로 약 2.2mm 튀어나온다. 나머지 두 변은 작은 칩 8개의 길이도 35mm라 튀어나오는 부분이 없다. 2+2에서는 긴 칩이 32.8mm로 조금 짧아 그 두 변에 약 1.1mm가 남는다. 이 자리에 냉각 블록의 테두리(14번)를 내려 SRAM에 닿게 한 경우를 계산했다. HBM은 스택당 20W다.

| 경우 | HBM 최고 | 접촉 면적 |
|---|---|---|
| 작은 칩 8개, 테두리 없음 | 68.8°C | 0 |
| **작은 칩 8개, 넓은 두 변** | **65.1°C** | 140mm² |
| 2+2, 테두리 없음 | 69.4°C | 0 |
| 2+2, 넓은 두 변 | 66.0°C | 140mm² |
| 2+2, 좁은 두 변 | 68.8°C | 59mm² |
| 2+2, 네 변 모두 | 64.4°C | 193mm² |

**넓은 두 변에서는 효과가 있고, 2+2의 좁은 두 변에서는 거의 없다.** 넓은 두 변만 식혀도 3.7°C 내려간다. 85°C를 넘지 않고 쓸 수 있는 메모리 전력으로 환산하면(D.1절처럼 변환기의 열까지 넣어서) 스택당 35.8W에서 45.0W로 26% 늘어난다.

전력을 나머지 두 변으로만 넣으면 전압 강하는 어떻게 될까?

| 전압 | 네 변에서 | 두 변에서 |
|---|---|---|
| 0.75V | 58.7mV(7.8%) | 142mV(19.0%) |
| 6V | 7.34mV(0.12%) | 17.8mV(0.30%) |

6V로 받으면 두 변만 써도 전압 강하가 작다. 그래서 **넓은 두 변은 냉각에, 나머지 두 변은 전력에** 쓰는 것이 가장 낫다.

**다만 전력을 넣는 두 변에는 선반이 필요하다.** 기둥이 HBM 옆으로 올라오므로, SRAM 층은 코어뿐 아니라 HBM 블록보다도 더 바깥으로 나와야 한다. 틈 0.5mm, 기둥 1.2mm, 끝 여유 0.3mm로 잡으면 한 변에 **약 2mm**가 필요하다(가정). 아래의 크기와 비용에는 이 선반을 넣었다.

- **변환기는 가장자리에 두지 않는 편이 낫다.** 거기서 0.75V로 낮추면 위 표처럼 8~19%를 잃는다. 마지막 변환기는 코어 바로 아래에 두고, 가장자리에는 고전압 기둥과 커패시터를 둔다. 변환기에 필요한 면적은 700A를 1mm²당 10A[36]로 나눈 약 70mm²다.
- **그 밖의 활용:** 외부 신호 회로, 시험용 접점, 냉각 블록의 밀봉부와 받침.

## D. HBM 세대와 전용 메모리

### D.1 세대 고르기

스택을 최고 속도로 돌릴 때의 전력을 모형에 넣어 계산했다. C절의 표와 달리 여기에는 전압 변환에서 나는 58W의 열도 넣었고, 위치는 코어 바로 아래의 SRAM 층이다. 이 열만으로도 스택당 20W인 기본안이 68.8°C에서 70.0°C로 올라간다. 전력은 대역폭 × 1비트당 에너지 × 8이다. HBM4E라면 4.0TB/s × 2.05pJ × 8 ≈ 66W다.

| 세대 | 스택당 대역폭 | 1비트당 에너지 | 스택당 전력 | HBM 최고 |
|---|---|---|---|---|
| HBM3E | 1.2TB/s | 3.44pJ, 출처[30] | 33W | 79.5°C |
| HBM4 | 2.0TB/s | 2.46pJ, 제조사가 밝힌 비율로 추정[37] | 39W | 88.3°C |
| HBM4E | 4.0TB/s | 2.05pJ, 제조사가 밝힌 비율로 추정[13] | 66W | 113.2°C |
| HBM5급 | 약 4TB/s | 전망치[38] | 100W | 146.0°C |

HBM3E는 11×11mm 자리에, 나머지는 HBM4 크기로 계산했다. HBM5의 공개된 규격은 아직 찾지 못했으며, 표의 값은 KAIST의 전망이다.

D램의 일반 한계인 85°C에 맞추면 스택당 35.8W까지 쓸 수 있다. 같은 전력으로 HBM4는 1.82TB/s, HBM4E는 2.19TB/s를 낸다. 가장자리까지 식히면(45.0W) HBM4E는 2.75TB/s다.

이 한계는 변환기의 열이 어디에서 나는지에 따라 달라진다. SRAM 층 전체에 고르게 퍼지면 33.9W(2.07TB/s), 코어 층에서 나면 36.1W(2.20TB/s)다.

**그래서 HBM4E를 고르되, 최고 속도의 약 55%로 낮춰 쓴다.** 발열이 같을 때 데이터를 더 많이 보낼 수 있고, 베이스 다이를 주문 제작하는 것도 이 세대부터 가능해진다[39]. SK하이닉스는 8단 32GB 제품의 양산을 시작했다[13]. 9개면 288GB, 약 20TB/s다. **반대로 말하면, 이 구조는 최신 HBM을 최고 속도로 쓰지 못한다.** 이 구조의 가장 큰 약점이다.

### D.2 처음부터 새로 만든다면

표준 HBM은 GPU 옆에 놓는 것을 전제로 만든 부품이다. 연산 층 아래에 놓을 메모리를 새로 설계한다면 다음과 같이 바꿀 수 있다.

- **얇게:** 12단 대신 4~8단, 두께 약 0.3mm
- **베이스 다이를 없애고** 그 기능을 SRAM 층으로 옮긴다
- **위로 연결:** 신호가 바닥이 아니라 윗면의 하이브리드 본딩을 통해 나간다
- **가장자리도 냉각:** C절의 테두리를 함께 쓴다

| 스택당 40W일 때(변환기 열 제외) | HBM 최고 |
|---|---|
| 표준 스택 | 87.8°C |
| 표준 스택 + 테두리 | 79.8°C |
| 얇은 전용 메모리 | 81.1°C |
| **얇은 전용 메모리 + 테두리** | **67.7°C** |
| 위 구성 + 가운데 구리 기둥 | 69.9°C |

변환기의 열까지 넣으면 85°C까지 쓸 수 있는 전력은 35.8W에서 76.8W로 약 두 배가 된다. 가운데에 구리 기둥을 넣는 안은 메모리 면적만 줄고 온도는 오히려 올라가서 제외했다.

**부담도 크다.** 바로 살 수 있는 표준 부품이 없고, D램 회사와 함께 개발해야 한다. 단수를 줄이면 용량도 줄어든다. 쌓기 전에 불량을 가려내기 어렵고, 온도가 높으면 D램을 더 자주 리프레시해야 한다.

**비슷한 시도도 이미 있다.** 삼성 zHBM은 D램을 프로세서 위에 바로 쌓고 1~4단 구성을 제시했다[40][41]. 마이크론은 vHBM[42]을, SK하이닉스도 로직 위에 쌓는 3D HBM[43]을 준비한다고 보도되었다. d-Matrix는 연산 칩을 전용 D램 위에 올렸다[48]. 앞의 세 구조는 D램이 위에 있고, MADANG은 d-Matrix처럼 로직이 위에 있다. 이 방식이 처음이라고 주장하지는 않는다.

## E. 크기

| 부품 | 기본안(작은 칩 8개) | 2+2 |
|---|---|---|
| 연산 칩 | 11×11mm 8개, 합계 968mm² | 32.8×11mm 2개 + 11×11mm 2개, 합계 964mm² |
| SRAM 층 | 약 19.8×19.5mm 4조각, 합계 1,540mm² | 같음 |
| HBM4E | 약 12.8×11mm 9개, 합계 1,267mm² | 같음 |
| 쌓아 올린 전체 면적 | 약 39.5×39mm(HBM 블록 39.5×35mm + 두 변에 선반 2mm씩) | 같음 |
| 쌓아 올린 높이(가정) | 약 1.1mm: HBM 0.775 + SRAM 0.1 + 코어 0.15 + 접합 0.06 | 같음 |
| 아래 기판(가정) | 인터포저 약 50×46mm, 패키지 약 75×75mm | 같음 |
| 수랭 블록까지 높이(가정) | 약 10mm | 같음 |
| 붙이는 부품 | 21개 | 17개 |

코어 전력을 두 변으로 넣는다고 보고 계산한 크기다. 그림처럼 네 변 모두에 기둥과 선반을 두면 SRAM 층은 약 1,700mm²가 된다. 그림은 실제 비율이 아니어서 선반이 2mm보다 넓어 보인다. 온도 모형에는 선반을 넣지 않았다.

## F. 비용

계산 코드: [`product.py`](../model/product.py)

한 개를 만드는 데 드는 **부품과 조립 비용**이다. 판매 가격이 아니며, 설계비와 마스크비는 뺐다. 300mm 웨이퍼 한 장에서 작은 칩은 514개, 긴 칩은 159개, SRAM 조각은 148개 나온다.

| 항목(달러) | 낮은 추정 | 중간 추정 | 높은 추정 |
|---|---|---|---|
| 연산 칩 | 496 | 580 | 714 |
| SRAM 층 | 630 | 835 | 1,332 |
| HBM 288GB | 4,723 | 11,520 | 13,824 |
| 접합과 패키지 | 1,100 | 2,000 | 4,000 |
| 수랭 블록 | 150 | 300 | 600 |
| 전력 부품, 기판, 시험 | 480 | 800 | 1,200 |
| 조립 실패로 인한 손실 | 841 | 3,768 | 11,452 |
| **합계(작은 칩 8개)** | **8,420** | **19,803** | **33,122** |
| 합계(2+2) | 8,340 | 19,213 | 31,110 |

| 넣은 값 | 낮은 / 중간 / 높은 추정 | 근거 |
|---|---|---|
| N2 웨이퍼 한 장 | 3만 / 3.3만 / 3.6만 달러 | 낮은 값은 보도[49], 나머지는 가정 |
| N5 웨이퍼 한 장 | 1.6만 / 1.75만 / 1.9만 달러 | 낮은 값은 보도[49], 나머지는 가정 |
| 결함(1cm²당) | 0.05 / 0.10 / 0.20 | 가정 |
| HBM 1GB | 16.4 / 40 / 48달러 | 낮은 값은 2026년 HBM4, 중간값은 HBM4E 전망의 하한(1Gb당 5달러 초과)이며 둘 다 TrendForce[51]. 높은 값은 가정 |
| SRAM 층의 관통 전극(TSV) 추가 비용 | 세 경우 모두 20% | 가정 |
| 부품당 접합 성공률 | 99.5 / 99 / 98% | 가정 |
| 접합, 냉각, 시험 | 표와 같음 | 가정 |

- **비용의 대부분은 HBM이다.** 중간 추정에서 부품 비용의 약 72%를 차지한다. 참고로 NVIDIA B200의 제조 원가는 약 6,400달러로 추정된 바 있다[53]. 다만 HBM 가격이 지금보다 훨씬 쌀 때의 추정이다.
- **조립에 실패하면 손실이 크다.** 하나만 잘못 붙여도 비싼 HBM까지 버려야 한다. 코어와 SRAM을 먼저 붙여 시험한 뒤 HBM과 합치면 중간값이 18,408달러로 줄어든다.
- **2+2의 비용도 거의 같다.** 약 3% 싸 보이지만, 위처럼 먼저 시험하면 18,529달러로 차이가 사라진다.

한 번만 드는 개발 비용은 별도다. 2nm급 칩을 처음부터 설계하는 비용은 약 7억 2,500만 달러로 추정된 적이 있다[52]. 마스크 한 벌은 N3에서 약 1,500만 달러이고[50] N2는 더 비쌀 것이다. 2+2에는 연산 칩 마스크가 한 벌 더 필요하다.

## G. 성능과 가상 비교

계산 코드: [`product.py`](../model/product.py)

### G.1 추정 방법

- **전력:** 코어 480W + SRAM 45W + 변환 손실 58W + 외부 연결과 여유 100W(가정) + HBM 322W(35.8W × 9) = **1,005W**. 35.8W라는 한계에는 변환 손실의 열이 들어 있다. 외부 연결 회로는 쌓은 칩 바깥에 둔다고 가정해, 그 100W는 온도 모형에 넣지 않았다. 안쪽에 두면 한계는 더 낮아진다.
- **연산:** 메모리를 뺀 전력 1W당 연산량을 공개 제품에서 구했다(8비트 부동소수점, FP8). B200 5.1, Rubin 9.4, MI455X 9.9TFLOPS/W다. 뒤의 두 값의 평균을 MADANG의 전력에 곱하면 **6.6PFLOPS**다. B200 수준이라면 3.5PFLOPS에 그친다.
- **대역폭:** 2.19TB/s × 9 = **19.7TB/s**. 변환기의 위치에 따라 18.6~19.8TB/s로 달라진다.

### G.2 숫자 비교

2026년 12월 27일에 확인한 공개 사양이다. **MADANG 줄만 계산상 추정치이고, 나머지는 제조사가 밝힌 최고값이다.** 그래서 대등한 비교는 아니다. B200은 최대 1,200W를 쓰는 버전이며, HGX B200 보드 기준으로는 NVIDIA가 GPU당 4.5PF로 표시한다[44]. Rubin은 NVIDIA가 밝힌 GPU 한 개의 값이다. 같은 페이지의 HGX Rubin NVL8 전체 값을 8로 나누면 GPU당 약 16.3PF, 16.3TB/s다.

| | 메모리 | 대역폭 | FP8 연산 | 전력 | 연산 1,000번당 바이트 |
|---|---|---|---|---|---|
| **MADANG(계산상 추정)** | 288GB | 19.7TB/s | 6.6PF | 1,005W | 3.00 |
| NVIDIA B200(1,200W 버전)[45] | 192GB | 8.0TB/s | 5.0PF | 1,200W | 1.60 |
| NVIDIA Rubin[44] | 288GB | 22.0TB/s | 17.5PF | 2,300W(분석 매체 보도[46]) | 1.26 |
| AMD MI455X[47] | 432GB | 23.3TB/s | 20.1PF | 2,500W | 1.16 |

| 1kW로 맞추면 | 대역폭 | FP8 연산 |
|---|---|---|
| **MADANG(계산상 추정)** | 19.6TB/s | 6.5PF |
| B200 | 6.7TB/s | 4.2PF |
| Rubin | 9.6TB/s | 7.6PF |
| MI455X | 9.3TB/s | 8.1PF |

연산 칩 면적당 성능도 비교하고 싶었지만 Rubin과 MI455X의 정확한 면적은 공개되지 않았다. Rubin의 두 칩이 각각 노광 한계 크기라고 보면(858mm² × 2) 1mm²당 10.2TFLOPS, MADANG은 968mm²에 6.8TFLOPS다. MADANG의 연산 성능을 제한하는 것은 면적이 아니라 전력이다.

### G.3 언어 모델을 돌린다면

Llama 3.1 70B를 8비트로 돌린다고 하자[54]. 가중치는 70.6GB이고, 대화 내용을 저장하는 KV 캐시는 토큰 하나에 2 × 80층 × 8 × 128 = 163,840바이트다. 한 사람이 4,096토큰을 쌓아 두면 0.67GB다. 대역폭은 최고값의 70%, 연산은 50%만 실제로 쓸 수 있다고 **모든 칩에 똑같이** 가정했다.

한 단계의 시간은 **메모리를 읽는 시간과 계산하는 시간 가운데 긴 쪽**이다. 64명이 동시에 쓸 때 MADANG은 다음과 같다.

- 읽을 데이터: 70.6 + 64 × 0.67 ≈ 113.5GB. 19.7TB/s의 70%로 읽으면 8.2ms
- 계산: 64 × 2 × 706억 ≈ 9.0조 번. 6.6PFLOPS의 50%로 하면 2.8ms
- 긴 쪽은 8.2ms이고 그동안 64토큰이 나오므로 1초에 약 7,800토큰. 변환기의 열이 SRAM 층 전체에 퍼지면 약 7,350토큰

| 초당 토큰 | 1명 생성 | 64명 동시 생성 | 64명 동시 생성, 1kW당 | 입력 처리 | 입력 처리, 1kW당 |
|---|---|---|---|---|---|
| **MADANG(계산상 추정)** | 194 | 7,776 | 7,736 | 23,259 | 23,139 |
| B200 | 79 | 3,156 | 2,630 | 17,705 | 14,754 |
| Rubin | 216 | 8,680 | 3,774 | 61,969 | 26,943 |
| MI455X | 229 | 9,193 | 3,677 | 71,282 | 28,513 |

다른 칩의 숫자도 실제 측정값이 아니라 같은 공식에 공개 사양을 넣은 값이다.

### G.4 불리한 점

- **총연산 성능은 최신 칩의 3분의 1 수준이다.** 긴 입력을 처리하는 작업에서는 전체 성능도, 1kW당 성능도 Rubin과 MI455X보다 낮다.
- **1kW당 생성량이 앞서 보이지만 그대로 믿을 수는 없다.** MADANG의 전력은 계산상 추정치이고, 비교한 제품의 전력은 칩 사이 연결과 여유분까지 포함한 최대값이다.
- **열 여유가 없다.** 위 숫자는 HBM이 정확히 85°C일 때의 값이다. 온도에 여유를 두려면 대역폭을 더 낮춰야 한다.
- **소프트웨어와 검증이 없다.** 실제 제품의 성능은 여기에 크게 좌우된다.

그래서 이 구조는 학습이나 긴 입력 처리보다 **대역폭이 중요한 토큰 생성**에 어울린다고 본다.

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

글, 그림, 모형 코드에는 [CC BY-NC 4.0](../LICENSE)을 적용한다.
