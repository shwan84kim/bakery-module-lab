# 문제 1 원인 분석 — 상품 목록이 점점 느려진다

코드는 고치지 않았다. 요청 주소 → 뷰 → 템플릿 → 모델 순서로 읽었다.

## 1. 왜 느린가 (원인)

요청 흐름: `/products/` → `catalog/urls.py:9` → `catalog/views.py:27 product_list` → `templates/catalog/product_list.html` → `catalog/models.py`의 `Product` 속성.

뷰는 상품 목록을 쿼리 1번으로 가져온다(`views.py:29`, `select_related`·`prefetch_related` 없음). 그런데 템플릿이 **행마다** 아래 값을 읽을 때 DB를 다시 부른다. 이것이 N+1 쿼리다.

| 템플릿 줄 | 읽는 값 | 행마다 나가는 쿼리 | 근거 |
|---|---|---|---|
| `product_list.html:20` | `product.category.name` | 1개 (종류를 지연 로딩) | `views.py:29`에 `select_related("category")` 없음 |
| `product_list.html:23` | `product.ingredient_names` | 1개 (재료 조회) | `models.py:54` `self.ingredients.order_by("name")` — 호출 때마다 쿼리 |
| `product_list.html:24` | `product.stock_total` | 1개 (재고 합계) | `models.py:62` `self.stocks.filter(...).aggregate(...)` |
| `product_list.html:27` | `product.rating_summary` (두 번 읽음) | 2개 (별점 합계, 두 번 호출) | `models.py:68` `self.reviews.filter(...).aggregate(...)`, 템플릿이 27번 줄에서 `{% if %}`와 출력으로 두 번 읽는다 |

행마다 1 + 1 + 1 + 2 = **5개**다.

### 계산한 쿼리 수와 잰 숫자 대조

행 수 × 5 + 고정 쿼리 수로 계산한다. 고정 쿼리는 상품 목록 1개(`views.py:29`)와 종류 필터 개수 1개(`category_nav`, `views.py:9-13`)다. `?category=`를 주면 종류 조회 1개(`views.py:33`)가 더해진다. `{{ products|length }}`(`product_list.html:5`)는 쿼리셋을 한 번 평가해 캐시하므로 반복문에서 목록 쿼리가 다시 나가지 않는다.

| 화면 | 행 수 | 계산 | 잰 값 |
|---|---|---|---|
| 케이크 `?category=cake` | 20 | 20 × 5 + 3 = 103 | 103 |
| 식빵·하드빵 `?category=bread` | 120 | 120 × 5 + 3 = 603 | 603 |
| 전체 `/products/` | 600 | 600 × 5 + 2 = 3,002 | 3,002 |

세 화면 모두 계산값과 잰 값이 같다. 사람이 붙여 준 케이크의 쿼리 패턴(별점 40개, 종류 20개, 재료 20개, 재고 20개, 한 번짜리 3개)과도 일치한다. 그래서 원인으로 본다. 쿼리 수가 늘어난 만큼 시간도 늘어난다(28.1ms → 163.6ms → 807.9ms, 참고값).

## 2. 어떻게 고칠까 — 방법 두 가지

| | 방법 A: 미리 가져오기 | 방법 B: DB에서 집계하기 |
|---|---|---|
| 내용 | 뷰에서 `select_related("category")` + `Prefetch`로 재료 · 재고(영업 매장) · 리뷰(숨김 제외)를 한꺼번에 가져오고, `models.py`의 세 속성이 미리 가져온 데이터가 있으면 그것을 파이썬으로 계산한다(없으면 지금처럼 쿼리). | 뷰에서 `annotate`로 재고 합계 · 별점 합계 · 리뷰 수를 계산해 붙이고, 템플릿이 그 값을 읽는다. 별점 반올림 표시는 템플릿 필터로 옮긴다. |
| 바꾸는 파일 | **3개**: `catalog/views.py` · `catalog/models.py` · `templates/catalog/product_list.html`(별점을 한 번만 읽도록 다듬는 정도) | **3개**: `catalog/views.py` · `templates/catalog/product_list.html` · `catalog/templatetags/bakery_format.py` |
| 쿼리 수 | 상품 수와 무관하게 고정(목록 1 + 재료 1 + 재고 1 + 리뷰 1 + 종류 필터 1 = 5, 종류를 고르면 6) | 더 적다(약 3) |
| 화면 값 | 값을 만드는 코드(R3 · R4 · R5)가 한 곳(`models.py`)에 그대로 있어 값이 바뀔 위험이 작다 | 규칙을 계산하는 곳이 둘로 갈라진다(목록은 필터, 상세는 모델 속성). 재고와 리뷰를 한 쿼리에서 함께 `annotate`하면 행이 곱해져 합계가 부풀려진다(R4 · R5 위험) — 서브쿼리로 나눠야 한다 |
| 상세 화면 | 속성이 그대로라 상세 화면의 별점 값이 그대로다 | 상세는 모델 속성을 계속 쓰므로 R5 계산이 두 벌이 된다 |

**추천: 방법 A.** 바꾸는 파일 수는 같지만(3개 대 3개) 변경이 작고, 규칙 계산 코드를 옮기지 않아 화면 값이 그대로일 가능성이 높다. 쿼리는 5~6개로 고정되어 테스트 기준(상품 수와 무관, 8개 이하)을 만족한다.

- 제약 1 · 2는 지킨다: 페이지를 나누지 않고, 요청마다 새로 가져오므로 결과를 저장해 두지 않는다(R7).
- 이 분석에서는 코드를 고치지 않았다. 실제로 쿼리 수가 5~6개가 되는지는 고친 뒤 `check.py 1 --label after`로 확인한다.

## 3. 고치면 어디까지 영향이 가는가

바꿀 코드: `catalog/views.py`의 `product_list`, `catalog/models.py`의 `Product.ingredient_names` · `stock_total` · `rating_summary`.

| 바꿀 코드 | 영향을 받는 화면 · 기능 | 근거(쓰는 곳) |
|---|---|---|
| `views.py:product_list` | 상품 목록 전체: 판매 중인 상품만 보임(R1), 종류 순서와 가나다순(R2), 종류 필터 · 종류 선택 시 목록, 상품명 링크(R6), 변경이 다음 요청에 바로 보임(R7) | `urls.py:9` → `views.py:27`, `product_list.html:17-19` |
| `models.py:Product.ingredient_names` | 목록의 주요 재료 칸(R3) | `product_list.html:23` (이 속성을 쓰는 곳은 이것뿐) |
| `models.py:Product.stock_total` | 목록의 재고 칸과 「품절」 표시(R4) | `product_list.html:24` (이 속성을 쓰는 곳은 이것뿐) |
| `models.py:Product.rating_summary` | 목록의 별점 칸(R5) **과 상품 상세 화면의 리뷰 제목 옆 별점** | `product_list.html:27`, `product_detail.html:21` |
| 종류 이름 표시 | 목록의 종류 칸 | `product_list.html:20` |

- **함께 영향받는 화면**: 상품 상세(`/products/<slug>/`)가 `rating_summary`를 같이 쓴다. 상세 화면은 `shop_views.py:14`가 상품 하나만 가져오므로 미리 가져온 데이터가 없다. 속성이 그 경우에는 지금처럼 쿼리로 계산해야 상세 화면 별점이 그대로다.
- **영향받지 않는 화면**: 홈(`views.py:home`은 `category_nav`만 쓴다), 장바구니 · 주문(`shop_views.py`), 픽업 예약(`reservations/views.py:21`은 자기 쿼리에 `select_related`를 이미 쓴다). 회원가 칸(`product_list.html:22`)은 요청 2의 범위라 건드리지 않는다.
- **체크리스트(`notes/keep-1.md`)에 없는 기능**: 목록의 종류 칸, 종류 필터 선택, 상품 상세 화면의 별점. 지금 체크리스트에는 예시 한 줄(재고 「품절」)뿐이다. 위 기능을 테스트로 지키려면 체크리스트에 더해야 한다.
- 영향 요약: 파일 3개를 바꾸면 상품 목록 전체(재료 · 재고 · 별점 · 종류 칸)와 상품 상세의 별점이 영향을 받는다.

## 4. 건드리지 않을 파일

- `templates/catalog/product_detail.html`, `catalog/templatetags/*`, `catalog/shop_views.py`, `reservations/*`, `bakery/*`
- 테스트와 검증 도구, `seeding.py`, `bakery/diagnostics.py`
