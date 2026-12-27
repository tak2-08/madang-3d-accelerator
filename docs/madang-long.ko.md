# MADANG(마당): 가운데를 비운 3D AI 가속기

[짧은 글](../README.ko.md) | [English](madang-long.en.md) | [中文](madang-long.zh.md) | **한국어** | [日本語](madang-long.ja.md)

> 연산 코어 8개를 네모난 고리로 놓고, 빈 가운데로 일체형 수랭 블록을 내려 보낸다. 코어 아래에는 SRAM, 그 아래에는 HBM을 쌓는다.

**이 글은 개념 제안이다.** 실제 칩도, 정밀 시뮬레이션도 없다. 온도와 전압 숫자는 가정을 공개한 간이 모형으로 계산했고, [코드](../model/)를 함께 올렸다. 글에 나오는 회사들은 이 제안과 관계가 없다.

**이름에 대해.** 한옥은 방들이 마당을 둘러싼다. 비어 있어서 쓸모가 있는 가운데, 그 모습이 이 구조와 닮아 MADANG이라고 붙였다.

![조립도](../images/01-assembled.png)

## 0. 아이디어 원문

> "9개 작은 코어 합친 큰 네모 도넛형 코어가 있고, 그 중앙에는 쿨링 블록이, 합친 큰 코어 상단에도 쿨링 블록이, 큰 코어 사이드로는 전력 공급이, 코어 하단에는 sram이 데이터 통로 역할을 해주면서 동시에 hbm을 코어 열기로 보호하며, sram 아래에는 hbm이."

이 한 문장이 출발점이다. 아래는 이 구상을 선행 연구와 계산에 비춰 다듬은 결과이고, 바꾼 점은 [10절](#10-원문에서-바꾼-것)에 모두 적었다.

## 1. 결론부터

- **구조:** 위에서 아래로 T자 수랭 블록, 코어 8개, SRAM 층, HBM 9개다.
- **길을 나눈다:** 열은 위와 가운데로, 코어 전력은 옆으로, HBM 전력과 신호는 아래로 다닌다.
- **얻는 것:** 가운데에 코어를 거치지 않는 열 출구가 생기고, 옆에서 넣는 전력이 멀리 가지 않아도 된다.
- **얻지 못하는 것:** 총전력이 같으면 꽉 찬 3×3보다 최고 온도가 낮아지지는 않는다.

## 2. 왜 도넛인가

3×3 격자는 아홉 칸이다. MADANG은 그중 여덟 칸에 코어를 놓고 가운데 한 칸을 냉각에 내준다. 이유는 세 가지다.

1. **모든 코어가 바깥 변에 닿는다.** 옆에서 전력을 넣을 때 가장 먼 곳이 가운데 코어인데, 그 코어가 없다. 0.75V를 네 변에서 바로 넣는 모형에서 전압 강하는 꽉 찬 3×3이 93mV, 도넛이 59mV였다. 이 차이에는 코어가 하나 적은 효과도 섞여 있다. 총전력을 같게 맞추면 83mV와 59mV로, 배치만으로 약 29% 줄어든다.
2. **아래층 열이 나갈 문이 생긴다.** 코어로 꽉 차 있으면 SRAM과 HBM의 열은 반드시 뜨거운 코어를 지나야 한다. 가운데를 비우면 코어를 거치지 않는 길이 하나 생긴다.
3. **수랭 블록이 내려앉을 자리가 된다.** 윗면만 덮던 냉각판이 가운데에서 SRAM 층에 직접 닿는다.

**대신 치르는 값도 있다.** 연산 칸 하나를 포기한다. 마주 보는 코어끼리는 길이 멀어져 평균 이동 거리가 2.0칸에서 2.29칸으로 늘고, 구멍을 건너는 신호는 SRAM 층으로 다녀야 한다. 작은 칩렛을 쓰면 수율이 좋아지지만, 그것은 도넛이 아니어도 얻는 장점이다.

## 3. 왜 코어와 HBM 사이에 SRAM인가

원래 생각한 이유는 두 가지였다.

**데이터 통로.** 이 이유는 그대로 살아남았다. HBM에서 가중치를 미리 가져와 담아 두고, 코어들이 함께 쓰는 캐시가 되고, 코어 사이 신호가 구멍을 건너는 다리가 된다. 다듬는 과정에서 역할이 하나 더 늘었다. 코어 밖으로 조금 내민 가장자리가 옆면 전력을 받는 선반이 된다.

**HBM을 열에서 보호.** 이 이유는 고쳐야 했다. SRAM 층은 실리콘이라 열을 막지 않고 잘 퍼뜨린다. 게다가 HBM도 스스로 열을 내고, 그 열은 위로 나가야 한다. SRAM과 HBM 사이에 단열층을 넣어 보니 HBM 최고 온도가 76°C에서 119°C로 오히려 올랐다.

그래서 SRAM은 방패가 아니라 **완충층**이다. 코어 전력의 절반이 3×3mm에 몰린다고 가정하면, SRAM 층이 있을 때 HBM 최고 온도가 약 2°C 낮았다(77.7°C에서 75.8°C). 도움은 되지만 크지 않다. SRAM을 가운데에 두는 가장 큰 이유는 열이 아니라 데이터다.

## 4. 구조

![잘라 본 모습](../images/02-cutaway.png)

![분해도](../images/03-exploded.png)

| 번호 | 부품 | 하는 일 |
|---|---|---|
| 1 | 일체형 T자 수랭 블록 | 윗판과 가운데 기둥이 한 덩어리다. 물길이 기둥 속까지 이어진다 |
| 2 | 연산 칩렛 8개 | 네모난 고리로 놓인다 |
| 3 | SRAM 층(4조각) | 공유 캐시, 코어 사이 통로, 전력을 받는 선반 |
| 4 | 냉각 자리 | 수랭 블록의 기둥이 SRAM에 닿는 곳 |
| 5 | HBM 9개 | 구멍 아래에도 하나 있다. 이 HBM이 가장 시원하다 |
| 6 | 테두리 전력 기둥 | 선반을 받치면서 코어 전력을 올린다 |
| 7 | 옆면 전력 레일 | 코어 전용 고전압 입력 |
| 8 | 패키지 바닥 | HBM 전력과 신호가 들어온다 |
| 9 | 물 입구와 출구 | |
| 10, 11 | 확장안 부품 | 밑면 수랭판, HBM 옆면 수랭 고리 |

모든 그림은 [모형 하나](../model/build_model.py)에서 나왔다. 층이 보이도록 두께를 크게 늘린 개념도이며 실제 비율이 아니다. 칩렛 크기는 11×11mm로 가정했다.

SRAM 층은 약 36×36mm라 노광 장비가 한 번에 찍는 크기(약 858mm²)를 넘는다. 그래서 네 조각으로 나누고, 조각마다 모서리가 가운데 냉각 자리에 닿게 했다. 네 변의 코어가 조각 사이를 이어 준다.

## 5. 열은 어디로 나가나

![단면도: 빨강과 파랑은 열, 주황은 코어 전력, 초록은 HBM 전력과 신호](../images/04-section.png)

그림에서 **빨강**은 코어를 거쳐 나가는 열, **파랑**은 가운데로 나가는 열, **주황**은 코어 전력, **초록**은 HBM 전력과 신호다.

윗판과 가운데 기둥을 따로 만들지 않고 한 덩어리로 만든다. 둘 사이에 접합면이 없어 그만큼 열이 덜 막힌다. 이 블록은 코어만 식히지 않는다. **아래에 있는 SRAM과 HBM도 일부 식힌다.**

코어 60W, HBM 20W, 물 40°C로 가정한 계산 결과다.

| 경우 | HBM 최고 | 가운데 HBM 평균 |
|---|---|---|
| 도넛, 가운데를 그냥 메움 | 97.8°C | 93.3°C |
| T자 블록, 일반 수랭판 수준 | 75.8°C | 61.7°C |
| **T자 블록, 미세 물길(기본안)** | **67.3°C** | **53.8°C** |
| 꽉 찬 3×3, 미세 물길, 같은 총전력 | 66.3°C | 63.4°C |

- **효과가 큰 곳은 가운데다.** 가운데 HBM은 꽉 찬 3×3보다 약 10°C 시원하다.
- **코어 바로 아래는 조금만 도움받는다.** HBM은 옆으로는 열이 잘 흐르지만 아주 얇다. 그래서 바깥쪽 HBM의 열은 대부분 여전히 코어를 거쳐 나간다.
- **최고 온도는 도넛이 이기지 않는다.** 최고 온도를 낮춘 것은 도넛이 아니라 물길이다.

그렇다면 시원한 자리를 어디에 쓸까? **뜨거운 회로를 그 위로 옮긴다.** 메모리 링크, 컨트롤러, 전압 변환기의 열 80W를 코어 아래에서 가운데 기둥 아래로 옮기자 SRAM 최고 온도가 81°C에서 69°C로, 코어는 75°C에서 64°C로 내려갔다(일반 수랭판 기준). 대신 가운데 HBM은 77°C까지 데워진다. 냉각 면에서는 이것이 도넛의 가장 쓸 만한 이점이라고 본다.

미세 물길의 냉각 성능(1m²에 1°C당 20만 W)은 2007년에 공개된 실리콘 미세 물길 냉각기의 추정치와 비슷하다[1]. 다만 그 장치는 넓이가 우리의 4분의 1쯤이었다. 같은 성능을 내려면 물도 4배쯤, 대략 1분에 5리터가 필요하다.

## 6. 전력은 어떻게 넣나

코어를 메모리 위에 올리는 구조는 이미 연구되고 있고, 가장 큰 약점이 전력이다. 아래에서 올라오는 전력이 메모리를 뚫고 지나가야 해서 전압이 많이 떨어진다[2]. 원래 아이디어의 **사이드 급전**이 바로 이 문제에 대한 답이 된다.

- **코어 전력은 옆에서.** 48V로 옆면 레일까지 받고 먼저 약 6V로 낮춘다. 테두리 기둥이 이 전력을 SRAM 선반으로 올리고, 코어 바로 아래에서 마지막으로 낮춘다.
- **HBM 전력과 신호는 아래에서.** 두 길이 겹치지 않아서 큰 코어 전류가 HBM을 뚫지 않는다.

코어와 SRAM에 525W를 보낸다면 48V에서 약 11A, 6V에서 약 88A다. 기둥 52개가 나누면 하나에 약 1.7A다. 6V로 층을 건널 때 전압 강하는 0.1% 수준이었지만, 0.75V로 그대로 보내면 8%에 가깝다. **높은 전압으로 옆에서 받는 것이 이 구조의 전제 조건이다.**

선반은 얇은 실리콘이라 허공에 내밀면 깨지기 쉽다. 그래서 기둥으로 받치고 사이를 몰드로 채운다. 변환 효율을 90%로 보면 변환기에서만 약 58W의 열이 더 나온다. 레일 쪽에서 되도록 많이 낮추고, 층 안의 변환기는 냉각이 좋은 곳에 두어야 한다.

## 7. 확장안 세 가지

### 7.1 HBM 옆면을 감싸는 수랭 고리

![HBM 옆면 수랭 고리](../images/06-option-ring.png)

T자 블록에 더해 도넛 모양 수랭 고리(11번)로 HBM 옆을 감싸는 안이다. SRAM 선반이 고리 위로 지나가므로 코어 전력도 옆에서 그대로 넣을 수 있다.

효과는 작았다. HBM 최고 온도가 67.3°C에서 66.5°C로, 일반 수랭판에서는 75.8°C에서 74.5°C로 내려갔다. HBM은 높이가 약 0.7mm라 옆면 넓이가 바닥 면적의 8%쯤이다. 그래서 옆면은 냉각보다 전력에 쓰는 쪽을 기본안으로 골랐다. HBM이 더 높아지면 고리의 가치도 조금 커진다.

### 7.2 밑면까지 식히기

![밑면 수랭](../images/05-option-underside.png)

HBM 아래에도 수랭판(10번)을 대는 안이다. 효과는 가장 크다. HBM 최고 온도가 67°C에서 51°C로 내려가고, 코어를 150W로 올려도 61°C에 머문다.

문제는 전력과 신호가 드나들 바닥이 막힌다는 점이다. 원리로는 가능하다. **전기가 다니는 길을 모두 테두리로 옮긴다.** 테두리 기둥으로 SRAM 층까지 올린 다음, 위로는 코어에, 아래로는 HBM에 나눠 준다. 대신 테두리가 좁아 신호 수가 제한되고, HBM이 위쪽에서 전력과 신호를 받도록 새로 설계되어야 한다. 물길 사이로 전극을 통과시키는 실리콘 냉각판도 연구된 적이 있다[3][4].

### 7.3 HBM 대신 저전력 LPDDR 쌓기

발열이 문제라면 메모리를 저전력 D램으로 바꾸면 어떨까? 메모리 전력이 스택당 20W에서 10W로 줄면 HBM 자리의 최고 온도는 67°C에서 59°C로 내려간다. 메모리 전력은 가장 효과가 큰 손잡이다.

하지만 LPDDR이라는 이름만으로 해결되지는 않는다. 한 추정에서는 배선 등을 뺀 D램 자체의 1비트당 에너지가 HBM 4.6pJ, LPDDR5X 5.0pJ로 비슷했다(세대가 다른 제품의 값이다)[5]. LPDDR이 전력을 적게 쓰는 데에는 대역폭이 낮은 몫도 크다. 이득을 보려면 두 가지가 필요하다.

- **수직으로 넓게 연결하기.** Qualcomm의 HBC가 이 방향이다. LPDDR5X를 연산 다이 위에 쌓았고, 전력당 대역폭이 HBM4의 5배를 넘는다고 회사가 밝혔다. 첫 제품의 샘플은 2027년 상반기 예정이다[6].
- **메모리 안에서 계산하기.** 삼성의 LPDDR5X-PIM은 내부 대역폭이 614GB/s로 외부 76.8GB/s의 8배다[7]. 데이터를 덜 옮기니 에너지를 아낄 여지가 있지만, 우리가 본 자료에는 전력 수치가 없었다.

LPDDR6은 LPDDR5X보다 전력 효율이 최대 21% 좋다고 한다[8]. 도움은 되지만 절반까지는 아니다. 그래서 대역폭이 중요한 기본안은 HBM으로 두고, **넓게 쌓은 LPDDR은 추론용 저전력 변형**으로 제안한다.

## 8. 어느 회사의 어떤 공정이 어울릴까

공개된 자료만 보고 고른 우리의 의견이다(2026년 12월 27일 기준). 회사의 참여나 보증을 뜻하지 않는다.

| 층 | 추천 조합 | 대안: 삼성 일괄 | 지금 상태 |
|---|---|---|---|
| 코어 | TSMC N2P, 이후 A16 | 삼성 SF2P, 이후 SF2Z | N2는 2025년 4분기 양산 시작. A16은 2027년으로 밀림[9]. 뒷면 전력을 쓰는 SF2Z는 2027년 계획[10] |
| SRAM 층 | TSMC N5 또는 N3급 | 삼성 4nm급 | SRAM은 최신 공정의 이득이 작아 한 세대 앞 공정이 알맞다고 봤다 |
| 코어와 SRAM 접합 | TSMC SoIC | 삼성 3D Cube-H | SoIC는 6µm 간격까지 와 있음[11]. 3D Cube-H는 2027년 초 개발 완료 목표로 보도됨[12] |
| HBM | SK하이닉스 HBM4/HBM4E | 삼성 HBM4 | SK하이닉스는 2026년 12월 27일 8단 HBM4E 양산 시작을 발표[13]. 삼성은 2026년 2월 HBM4 출하[14]. 마이크론은 HBM4 증산, HBM4E 샘플 단계[15] |
| 조립 | TSMC CoWoS | 삼성 자체 패키징 | CoWoS는 5.5배 크기를 생산 중[16] |

**추천은 TSMC와 SK하이닉스 조합이다.** 코어, SRAM 층, 접합, 조립을 한 파운드리에서 맞출 수 있고, SK하이닉스는 HBM4 베이스 다이부터 TSMC 로직 공정을 쓴다고 밝혔다[13]. **대안은 삼성이다.** 로직, HBM, 패키징을 한 회사가 모두 가진 점이 강점이고, 핵심 접합 기술이 아직 개발 중인 점이 약점이다.

**인텔은 가장 가까운 양산 사례다.** Xeon 6+(Clearwater Forest)는 18A 연산 타일 12개를 L3 캐시가 든 Intel 3 베이스 타일 3개 위에 올렸다[17]. MADANG의 위쪽 절반과 닮았다.

**아직 어느 회사도 내놓지 않은 부분**(우리가 찾은 범위에서)은 다음과 같다.

- 로직과 SRAM 층을 HBM 여러 개 위에 한꺼번에 붙이는 공정
- HBM을 비켜 올라가는 고전압 테두리 기둥
- 높이가 다른 두 면에 동시에 닿는 일체형 수랭 블록

## 9. 이미 있는 것과 다른 점

부품 하나하나는 새롭지 않다. 먼저 나온 것들을 적어 둔다.

- **d-Matrix Raptor:** 연산 다이를 D램 위에 올리고 위에서 식힌다. 가장 가까운 사례다[18].
- **Qualcomm HBC:** LPDDR을 연산 다이 위에 쌓는다. 순서가 반대라 연산 다이가 D램 아래에 있다[6].
- **imec의 HBM-on-GPU 연구:** HBM을 GPU 위에 올린 구조를 분석해, 클럭을 낮추고 양면을 식히는 등 여러 조치로 최고 온도를 141.7°C에서 70.8°C로 낮췄다[19].
- **AMD 9800X3D, 후지쯔 MONAKA:** SRAM 다이를 코어 아래에 둔다[20][21].

MADANG이 더하는 것은 조합이다. **코어를 고리로 놓고, 그 구멍으로 일체형 수랭 블록을 SRAM까지 내리고, 옆면을 코어 전력에만 쓴다.** 이 조합과 똑같은 것은 찾지 못했다. 그렇다고 세계 최초라고 주장하지는 않는다. 특허까지 모두 조사한 것은 아니다.

## 10. 원문에서 바꾼 것

| 원문 | 바꾼 내용 | 이유 |
|---|---|---|
| 코어 9개 | 코어 8개와 가운데 냉각 칸 1개 | 3×3에서 가운데를 비우면 8개가 남는다 |
| 중앙과 상단의 쿨링 블록 | 물길이 든 일체형 T자 블록 | 접합면을 없애고 더 많은 열을 빼낸다 |
| SRAM이 HBM을 열에서 보호 | 데이터 통로이자 완충층 | 열을 막으면 HBM이 더 뜨거워진다 |
| 사이드 전력 공급 | 코어 전용 고전압 급전, HBM은 아래에서 | 낮은 전압으로는 손실이 크다 |
| 열을 "원천 차단", "지연 없이" 공급(초안의 표현) | 일부 식힘, 거리를 줄임 | 확인할 수 없는 말이라 뺐다 |

## 11. 솔직하게 말하면

- **HBM 전력을 낮게 잡았을 수 있다.** 20W는 공개 자료의 15~30W 범위에서 고른 값이다[22]. HBM4를 최대 속도로 쓰면 더 높을 수 있다. 30W면 최고 76°C, 60W면 100°C까지 올라 D램의 일반 한계인 85°C를 넘는다.
- **높이 맞추기.** 일체형 블록은 코어 윗면과 SRAM 윗면에 동시에 닿아야 한다. 수십 µm의 차이를 무엇으로 메울지가 숙제다.
- **열팽창.** 구리와 실리콘은 늘어나는 정도가 달라 가운데 기둥 주변에 힘이 쌓인다. 실리콘으로 만든 냉각 블록도 후보다.
- **물의 문제.** 좁은 물길의 압력 손실, 막힘, 누수를 풀어야 한다. 물을 25°C로 낮추면 HBM 최고 온도가 52°C까지 내려가지만, 이슬이 맺힐 수 있다.
- **옆면 전력.** 고전압 기둥, 선반의 강도, 변환기의 열과 크기는 검증되지 않았다.
- **외부 신호.** 코어의 외부 신호는 HBM을 지나거나 테두리를 써야 한다. 어느 쪽도 공짜가 아니다.
- **조립 수율.** 칩렛 8개, SRAM 4조각, HBM 9개를 붙이는 21번이 각각 99% 성공해도 모두 성공할 확률은 81%다. 작은 칩렛으로 얻은 이득을 조립에서 잃을 수 있다.
- **모형의 한계.** 물의 흐름과 복잡한 전력 분포는 계산하지 않았다. 숫자는 방향을 보는 용도다.

이 구조에서 가장 먼저 확인할 것은 세 가지다. 고전압 옆면 급전이 되는가, 블록이 두 높이에 잘 닿는가, HBM4를 최대로 돌려도 85°C를 지키는가.

## 12. 계산 방법

여기 나온 온도와 전압은 [thermal.py](../model/thermal.py)와 [power.py](../model/power.py)로 계산했다. 무엇을 풀었고 어떤 값을 넣었는지, 계산기로 따라 할 수 있는 예까지 적는다.

### 12.1 온도: 어떤 방정식을 풀었나

시간이 충분히 지나 온도가 더 변하지 않는 상태를 계산했다. 이때는 어느 지점에서나 **들어온 열과 그 자리에서 생긴 열의 합이 나간 열과 같다.** 식으로 쓰면 열이 생기는 정상 상태 열전도 방정식이다.

```math
\frac{\partial}{\partial x}\left(k_{xy}\frac{\partial T}{\partial x}\right)+\frac{\partial}{\partial y}\left(k_{xy}\frac{\partial T}{\partial y}\right)+\frac{\partial}{\partial z}\left(k_{z}\frac{\partial T}{\partial z}\right)+q=0
```

- $`T`$: 온도(°C)
- $`k_{xy}`$, $`k_z`$: 가로 방향과 세로 방향의 열전도율(W/mK). 클수록 열이 잘 흐른다. HBM은 D램을 겹겹이 쌓은 것이라 세로로는 열이 훨씬 덜 흐르므로 둘을 나눴다
- $`q`$: 1m³에서 생기는 열(W/m³). 코어, SRAM, HBM의 전력을 각자의 부피로 나눈 값이다

### 12.2 작은 칸으로 나누기

이 방정식을 컴퓨터로 풀려고 구조를 작은 칸으로 나눴다(유한체적법). 구조가 좌우와 앞뒤로 대칭이라 4분의 1인 18×18mm만 계산했다. 가로는 0.5mm 칸 36×36개, 세로는 18층이고 모두 23,328칸이다. 이웃한 두 칸 사이에 흐르는 열은 온도 차이에 비례한다.

```math
Q_{ab}=G_{ab}\,(T_a-T_b)
```

$`G`$는 열이 얼마나 쉽게 흐르는지를 나타내는 값(W/K)이다. 옆 칸과는 두 열전도율의 조화평균을 쓰고, 위아래 칸과는 각 칸 절반의 열저항을 직렬로 더한다.

```math
G_{side}=\frac{2k_ak_b}{k_a+k_b}\,t \qquad G_{up}=\frac{s^2}{\dfrac{t_a}{2k_a}+\dfrac{t_b}{2k_b}}
```

- $`s`$: 칸의 가로 크기(0.5mm)
- $`t`$: 층의 두께. 옆으로 흐를 때는 면적 $`s\,t`$를 거리 $`s`$로 나누므로 $`t`$만 남는다

### 12.3 물이 가져가는 열

물의 흐름은 직접 풀지 않았다. 대신 표면이 물보다 1°C 뜨거울 때 1m²에서 물이 가져가는 열을 $`h`$ 하나로 나타냈다.

```math
q''=h\,(T_s-T_w) \qquad G_w=\frac{s^2}{\dfrac{1}{h}+\dfrac{t}{2k}}
```

- $`q''`$: 1m²를 지나는 열(W/m²)
- $`T_s`$, $`T_w`$: 표면 온도와 물 온도

윗판은 맨 윗면 전체에 이 식을 썼다. 기본안의 **가운데 기둥**은 SRAM 위 접촉층(0.06mm) 바로 위에 있는 0.05mm 구리층에서도 물이 열을 가져가도록 했다. 물길 하나하나의 모양은 그리지 않았고, 그 효과를 바닥 면적 기준의 $`h`$에 담았다. 일반 수랭판의 경우 기둥은 속이 찬 구리로 두었다. 밑면에는 약한 냉각을 주었고, 바깥 옆면으로는 열이 나가지 않는다고 보았다.

### 12.4 풀고 검산하기

칸마다 열의 출입을 맞추면 미지수가 23,328개인 연립방정식이 된다.

```math
\sum_{b}G_{ab}(T_a-T_b)+G_w(T_a-T_w)=Q_a \quad\Rightarrow\quad A\,\theta=Q,\quad \theta=T-T_w
```

$`Q_a`$는 칸 $`a`$에서 생기는 열이고, $`G_w`$는 물이나 바깥 공기에 닿는 칸에만 있다. 켤레기울기법으로 오차가 10억분의 1이 될 때까지 풀었다. 그다음 두 가지를 확인했다.

- **열의 합:** 들어간 705W와 나온 열의 차이가 0.1%보다 크면 프로그램이 멈춘다
- **칸 크기:** 가로 칸을 절반(0.25mm)으로 줄여도 기본안의 HBM 최고 온도는 0.03°C만 달라졌다

### 12.5 넣은 값

| 항목 | 값 | 근거 |
|---|---|---|
| 코어 전력 | 60W × 8 | 가정 |
| SRAM 전력 | 5W × 9 | 가정 |
| HBM 전력 | 20W × 9 | 공개 범위 15~30W에서 고름[22] |
| HBM 열전도율(가로 / 세로) | 100 / 7 W/mK | 측정값[23] |
| HBM 높이 | 0.72mm | 가정. 규격 한도인 0.775mm로 바꿔도 약 0.6°C 상승 |
| 실리콘 / 구리 열전도율 | 120 / 390 W/mK | 일반적인 재료 값 |
| 몰드 열전도율 | 0.8 W/mK | 가정 |
| HBM과 SRAM 사이 접합층 | 0.05mm, 2 W/mK | 가정 |
| SRAM과 코어 사이 접합층 | 0.01mm, 2 W/mK | 가정 |
| 코어와 냉각 블록 사이 접촉층 | 0.05mm, 5 W/mK | 가정 |
| SRAM / 코어 / 구리판 두께 | 0.1 / 0.15 / 2mm | 가정 |
| 일반 수랭판의 h | 50,000 W/m²K | 가정 |
| 미세 물길의 h | 200,000 W/m²K | 공개 추정치와 비슷[1] |
| 밑면의 h와 바깥 온도 | 100 W/m²K, 40°C | 가정 |
| 물 온도 | 40°C | 가정 |

다이는 11×11mm, 간격은 12mm다. 단열층을 넣은 경우는 HBM과 SRAM 사이 접합층을 0.1mm, 0.3W/mK인 층으로 바꿨다.

### 12.6 손으로 따라 해 보기

기본안에서 바깥쪽 HBM의 맨 아래가 몇 도인지, 열이 위로만 곧게 흐른다고 보고 계산해 보자. 다이 넓이는 0.000121m²다. 1m²당 열은 HBM 165,000W, SRAM 41,000W, 코어 496,000W이고 모두 더하면 702,000W다. 층마다 오르는 온도는 **1m²당 열 × 두께 ÷ 열전도율**이다.

| 층(아래에서 위로) | 계산 | 온도 차이 |
|---|---|---|
| HBM 속 | 165,000 × 0.00072 ÷ (2 × 7) | 8.5°C |
| HBM과 SRAM 사이 접합층 | 165,000 × 0.00005 ÷ 2 | 4.1°C |
| SRAM | 186,000 × 0.0001 ÷ 120 | 0.2°C |
| SRAM과 코어 사이 접합층 | 207,000 × 0.00001 ÷ 2 | 1.0°C |
| 코어 | (455,000 × 0.00005 + 702,000 × 0.0001) ÷ 120 | 0.8°C |
| 접촉층 | 702,000 × 0.00005 ÷ 5 | 7.0°C |
| 구리판 | 702,000 × 0.002 ÷ 390 | 3.6°C |
| 물 | 702,000 ÷ 200,000 | 3.5°C |
| **합계** |  | **28.7°C** |

- HBM을 2로 나누는 이유는 열이 바닥에서 한꺼번에 들어오지 않고 높이 전체에서 고르게 생기기 때문이다
- SRAM에는 HBM의 열과 SRAM 자신의 열 절반이 지나간다
- 코어의 열은 아래쪽 0.05mm에서 생긴다고 보았다. 그래서 그 층에는 아래에서 올라온 열과 코어 열의 절반이 지나간다

물 40°C에 28.7°C를 더하면 **68.7°C**다. 모형의 답은 **67.3°C**로 1.4°C 낮다. 모형에서는 열이 옆으로도 퍼지고, 약 3W는 밑면으로 나가기 때문이다. 일반 수랭판으로 바꾸면 손계산은 79.3°C, 모형은 75.8°C로 차이가 더 커진다. 냉각이 약할수록 열이 구리판에서 옆으로 더 퍼진다.

이 표를 보면 어디를 고쳐야 할지도 보인다. HBM 속(8.5°C)과 접촉층(7.0°C)이 가장 큰 고비다.

### 12.7 전압 강하

같은 방법을 전기에 썼다. 네 변에서 전력을 받는 36×36mm 구리판을 0.25mm 칸 144×144개로 나눴다.

```math
\frac{1}{R_s}\left(\frac{\partial^2 V}{\partial x^2}+\frac{\partial^2 V}{\partial y^2}\right)+J=0 \qquad R_s=\frac{\rho}{d}
```

- $`V`$: 가장자리에서 그 지점까지 떨어진 전압
- $`J`$: 1m²에서 코어가 끌어 쓰는 전류(A/m²)
- $`R_s`$: 구리판의 면저항. 비저항 $`\rho`$(1.72×10⁻⁸Ωm)를 두께 $`d`$(20µm)로 나눈 0.00086Ω이다

전류는 갔다가 돌아오므로 결과에 2를 곱한다. 손으로도 어림할 수 있다. 코어 하나는 0.75V에서 60 ÷ 0.75 = 80A를 쓴다. 이 전류가 한 변에서만 들어와 12×12mm 칸에서 고르게 쓰인다면 다음과 같다.

```math
2\times\frac{R_s\,I}{2}=2\times\frac{0.00086\times 80}{2}\approx 0.069\ \mathrm{V}
```

손계산은 69mV, 모형은 59mV다. 모형에서는 옆 칸의 구리를 돌아서 들어오는 전류도 있기 때문이다. 기둥과 접점의 저항은 0으로 두어 실제보다 낙관적이다.

### 12.8 그 밖의 기준

- HBM4 9개를 규격 수치로 단순 합산하면 18TB/s다. 36GB 제품을 쓰면 324GB다. 실제 성능을 뜻하지는 않는다
- 가정을 바꿔도 순서가 유지되는지 [확인한 결과](../model/sensitivity.txt)도 올렸다

## 출처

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

## 라이선스

글, 그림, 모형 코드는 [CC BY-NC 4.0](../LICENSE)이다. 핵심 아이디어는 tak2-08이 냈고, 조사와 계산, 그림, 글 정리에는 AI의 도움을 받았다.

연락처: [dsclub2023@gmail.com](mailto:dsclub2023@gmail.com)
