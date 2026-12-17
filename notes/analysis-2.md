# 문제 2 원인 분석 — 골드 회원 금액이 화면마다 다르다

코드는 고치지 않았다. 읽은 곳은 모두 `파일:줄`이다. 코드에서 독립적으로 분석한 뒤 마지막에 이전 메모와 대조했다(§6).

## 0. 제약 (`docs/rules-2.md`)

- 제약 1: 할인율은 `MEMBER_DISCOUNT_RATES`(`bakery/settings.py:69`) 한 곳에서만 정한다.
- 제약 2: 뷰 · 템플릿에 할인 숫자 · 문구(`0.9`, `10%`)와 10원 버림 규칙을 직접 적지 않는다.
- 제약 3: 설정값(gold 10)은 바꾸지 않는다.
- 제약 4: 「3,910원」 형식과 화면 구성은 그대로 둔다.
- 후보에서 뺀 방법: 설정을 15%로 바꾸기, 뷰마다 `0.85` · `15%` 적기, 뷰에 버림 식 한 번 더 적기, 표시 형식 바꾸기.

## 1. 요청 흐름

- 목록: `catalog/templatetags/member.py:14-18`의 필터 `member_price`. `rate = settings.MEMBER_DISCOUNT_RATES[tier]`(16) → `discounted = price*(100-rate)//100`(17) → `discounted - discounted % 10`(18). 템플릿은 `templates/catalog/product_list.html:22`(`{% load bakery_format member %}`는 2행).
- 상세: `catalog/shop_views.py:14-28 product_detail`. 17~19행이 같은 식이고 `product_detail.html:9`가 `|won`으로 출력한다.
- 장바구니: `shop_views.py:59-75 cart_view`. 68~70행에서 gold면 `int(Decimal(product.price * 0.9).quantize(Decimal("1E1"), rounding=ROUND_HALF_UP))`. 단가 × 수량은 73행, 합계는 74행이다. 템플릿은 `cart.html:13` · `:20`.
- 주문: `shop_views.py:79-101 order_create`. 91~92행 `int(product.price * 0.9) // 10 * 10`. 저장은 96행 `OrderLine`(`models.py:113`), 화면은 `order_complete.html:12` · `:19`.
- 배너: `templates/base.html:57`이 `partials/header_extra.html`을 모든 화면에 넣고, 그 11행에 「골드 회원 10% 할인」이 적혀 있다. 등급 값은 `catalog/context_processors.py:6-13`이 넘긴다(`bakery/settings.py:43`에 등록).

## 2. 숫자로 원인 가리기 (정가 4,350원 · 골드 · 2개)

코드의 식을 직접 계산해 잰 값과 맞췄다.

| 화면 | 코드에서 읽은 식 | 계산 | 잰 값 |
|---|---|---|---|
| 목록(`member.py:16-18`) | 4350×(100−10)//100 = 3915 → 3915−3915%10 | 3,910 | 3,910 |
| 상세(`shop_views.py:17-19`) | 같은 식 | 3,910 | 3,910 |
| 장바구니 단가(`:70`) | `4350*0.9` = 3915.0(부동소수점으로 정확히 3915.0). `Decimal(3915.0)`을 10 단위 `ROUND_HALF_UP` 하면 3915는 3910과 3920의 한가운데라 올림 | **3,920** | 3,920 |
| 장바구니 합계(`:73-74`) | 3,920 × 2 | 7,840 | 7,840 |
| 주문 단가 · 합계(`:92`) | `int(3915.0)//10*10` = 3,910, × 2 | 7,820 | 7,820 |
| 배너(`header_extra.html:11`) | 템플릿 문구 | 「골드 회원 10% 할인」 | 같음 |

- 규칙(P2): 4,350 × 90 ÷ 100 = 3,915 → 버림 3,910원. 장바구니만 **반올림**이라 규칙과 다르다. 사람이 본 두 금액 3,910원(상세)과 3,920원(장바구니)이 모두 이 계산에서 나온다.
- 15%로 덮어썼을 때: 목록 · 상세는 설정을 읽어 4350×85//100 = 3697 → 3,690원으로 따라간다. 장바구니 3,920 · 주문 3,910 · 배너 10%는 설정과 무관한 `0.9` · `10%`라 그대로다. 측정(`harness/results/2/measure-repro.json`)의 설정 반영 2/5와 맞는다.
- 버린 후보: 목록 · 상세 계산 오류(3,910이 규칙과 같다), 주문 계산 오류(7,820이 규칙과 같다, 다만 `0.9` 하드코딩), 표시 형식 문제(`|won` 한 필터를 모든 화면이 쓴다). 이 후보들로는 장바구니의 3,920이 나오지 않는다.
- 추가로 확인한 점: 반올림이 어긋나는 조건은 「정가 끝자리가 5」가 아니라 「할인 뒤 값의 일의 자리가 5 이상」이다. 2,995원 골드는 `2995*0.9` = 2695.5 → 장바구니 2,700원이고 규칙은 2,690원이다. 5,000원 · 2,990원은 우연히 같다(4,500 · 2,690). 이 부분은 식으로 계산했고 화면으로는 재지 않았다.

## 3. 고칠 방법 두 가지

| | 방법 A (추천) | 방법 B |
|---|---|---|
| 내용 | `member.py`에 「정가 · 등급 → 회원가」(설정 읽기 + 10원 버림)와 할인율 함수를 한 곳에 둔다. 상세 · 장바구니 · 주문 뷰가 이를 부르고, 컨텍스트 프로세서가 할인율을 넘겨 배너 템플릿이 출력한다 | 새 `catalog/pricing.py`로 계산을 옮기고 `member.py` · 뷰 · 컨텍스트 프로세서가 부른다 |
| 바꾸는 파일 | 4개 | 5개(새 파일 1개 포함) |
| 화면 값 위험 | 목록 · 상세 · 주문 그대로, 장바구니 3,920 → 3,910(고칠 값) | 같음 |
| 제약 충돌 | 없음 | 없음 |
| 단점 | 뷰가 `templatetags` 모듈을 가져오는 구조가 다소 어색하다 | 파일이 하나 늘고 새 파일이 생긴다 |

- 방법 C(각 뷰에 `settings`를 읽는 식을 복사)는 설정 참조가 4곳이 되고 뷰에 버림 규칙이 남아 제약 2에 걸려 뺐다.
- 추천은 A다. 화면 값은 그대로 두고(제약 4) 바꾸는 파일이 적다.
- 구현 주의: 일반 등급은 정가 그대로여야 한다(P1). `rate`가 0이어도 끝자리가 있는 정가(2,995)는 10원 버림에 걸리므로, 일반에는 버림을 적용하지 않는다.
- 배너는 `header_extra.html:11`의 `10`을 컨텍스트 프로세서가 설정에서 읽어 넘긴 값으로 바꾼다. 나머지 글자는 그대로다.

## 4. 15%로 바꿀 곳 수 = 4곳

| 구분 | 곳 | 이유 |
|---|---|---|
| 설정 1곳 | `bakery/settings.py:69` `MEMBER_DISCOUNT_RATES = {"basic": 0, "gold": 10}` | 운영팀이 바꾸는 값(제약 3) |
| 설정을 읽지 않는 곳 3곳 | `catalog/shop_views.py:70` | 장바구니: `0.9` 하드코딩 + 반올림 |
| | `catalog/shop_views.py:92` | 주문: `0.9` 하드코딩 |
| | `templates/partials/header_extra.html:11` | 배너 문구 `10%` 하드코딩 |

- 설정을 읽는 곳은 `shop_views.py:17`(상세)과 `member.py:16`(목록)이다. 이 둘은 설정만 바꾸면 따라간다.
- 측정(`measure-repro.json`)의 설정 참조 2곳 · 하드코딩 3곳과 같다.

## 5. 범위와 영향

검색(앱 전체 `*.py` · `*.html`)

| 검색어 | 결과 |
|---|---|
| `MEMBER_DISCOUNT_RATES\|0\.9\|10%\|member_price\|ROUND_HALF_UP` | settings.py:69 · shop_views.py:17,18-19,22,70,92 · member.py:14,16 · product_list.html:22 · product_detail.html:9 · header_extra.html:11 (테스트 · harness 안내 문구는 제외) |
| `{% load` | `member` 필터는 `product_list.html:2`만 쓴다. cart · order_complete · detail은 `bakery_format`만 쓴다 |
| `member_tier` | context_processors.py:9 · header_extra.html:6,7,11 · cart.html:5 · product_detail.html:9 · product_list.html:14,22 |
| `header_extra` | `templates/base.html:57` 한 곳(모든 화면이 base 상속: 홈 · 목록 · 상세 · 장바구니 · 주문 완료 · 픽업 예약) |
| `context_processors` | `bakery/settings.py:43`(모든 템플릿에 적용) |

- 수정 파일(근거):
  - `catalog/shop_views.py`: 장바구니(:70) · 주문(:92) 하드코딩, 상세(:17-19) 식 중복
  - `catalog/templatetags/member.py`: 공용 계산을 둘 자리(목록이 쓰는 필터)
  - `catalog/context_processors.py`: 모든 화면에 할인율을 넘기는 곳
  - `templates/partials/header_extra.html`: `10%` 직접 기재(:11)
- 건드리지 않을 파일(근거):
  - `bakery/settings.py`: 제약 3, 설정 이름이 이미 한 곳이다.
  - `templates/catalog/product_list.html` · `product_detail.html` · `cart.html` · `order_complete.html`: 값은 뷰가 주고 템플릿은 `|won` 출력만 한다(제약 4).
  - `catalog/models.py` · `catalog/views.py`: 금액 계산이 없다.
  - `templates/base.html`: 포함만 한다.
  - `reservations/` 전체: 문제 3 파일이다.
  - 테스트 · harness · `catalog/seeding.py` · `bakery/diagnostics.py`: 「폴더」 표상 고치지 않는다.
- 함께 영향받는 화면: 상품 목록 회원가 칸 · 상품 상세 회원가(계산 공유), 헤더 배너가 보이는 모든 화면(홈 · 목록 · 상세 · 장바구니 · 주문 완료 · 픽업 예약).

영향받는 기능

| 기능 | 지킬 기능 번호 | 기능 ID |
|---|---|---|
| 일반 등급 정가 표시 | P1 | F-PRICING-001 |
| 골드 회원가 = 정가 × (100−할인율) ÷ 100, 10원 미만 버림 | P2 | F-PRICING-002 |
| 줄 금액 · 합계 | P3 | F-PRICING-003 |
| 헤더 배너 할인율 | P4 | F-PRICING-004 |
| 주문 저장 · 장바구니 비움 | O1 | F-PRICING-005 |
| 장바구니 단가 = 상세 회원가 | C1(재현) | F-PRICING-006 |
| 할인율 설정만 바꾸면 다섯 화면이 따라감 | G1(재현) | F-PRICING-007 |
| 설정 한 곳에서만 읽고 화면 코드에 숫자 없음 | G2(재현) | F-PRICING-008 |

- 영향 요약: 파일 4개를 바꾸면 장바구니 단가 · 합계, 주문 완료 금액, 상세 · 목록의 골드 회원가, 모든 화면 헤더의 할인 배너가 영향을 받는다.

## 6. 이전 분석과 대조

- 원인 · 방법 · 수정 파일 · 15% 4곳은 이전 메모와 같다.
- 보강 두 가지. 반올림이 어긋나는 조건은 「할인 뒤 값의 일의 자리가 5 이상」이 맞다(이전 메모의 「끝자리 5 미만이면 우연히 같다」는 정확하지 않았다). 영향 범위 표 `order_create` 행에 O1을 더했다.
