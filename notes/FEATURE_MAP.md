# 기능 · 코드 · 테스트 매핑

파일을 고쳤을 때 그 영향 범위의 테스트만 골라 돌리기 위한 표다. 한 행 = 기능 하나. 선별 · 유지 규칙은 CLAUDE.md 「공통 규칙」, ID 규칙은 「이름 규칙」을 따른다. 이 파일은 담당 서브에이전트가 직접 쓰지 않고 메인 대화가 보고를 받아 적는다.

- 「공용」 = 모든 화면이 실행하는 코드다. 바뀌면 영향 범위를 가를 수 없으니 테스트를 전부 돌린다(아래 「공용 파일」).
- 테스트 칸의 `ID → 이름`에서 이름은 `def test_…` 함수 이름이다. 테스트 칸이 빈 행은 ID와 테스트를 아직 잇지 않은 기능이다(ID 검사가 건너뛴다).
- ID 검사: `.\.venv\Scripts\python.exe manage.py test catalog.tests.test_2_ids reservations.tests.test_3_ids`

## 문제 1 — 상품 목록 (CATALOG)

문제 1의 테스트는 베이스라인(`baseline-1`) 뒤에는 고치지 않으므로 테스트 주석에는 ID가 없다. 이 표가 ID의 유일한 기록이다.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | `catalog/views.py:product_list` | T-CATALOG-001-FUNC-001 → test_r1_only_active_products_are_listed | R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | `catalog/views.py:product_list` | T-CATALOG-002-FUNC-001 → test_r2_ordered_by_category_then_name<br>T-CATALOG-002-FUNC-002 → test_r2_category_order_beats_name_order | R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | `catalog/models.py:Product.ingredient_names`(공용) · `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-003-FUNC-001 → test_r3_three_ingredients_show_all_without_rest<br>T-CATALOG-003-FUNC-002 → test_r3_four_ingredients_show_three_and_rest_one<br>T-CATALOG-003-FUNC-003 → test_r3_five_ingredients_sorted_by_name<br>T-CATALOG-003-FUNC-004 → test_r3_no_ingredients_show_empty | R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | `catalog/models.py:Product.stock_total`(공용) · `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-004-FUNC-001 → test_r4_sums_only_open_stores<br>T-CATALOG-004-FUNC-002 → test_r4_stock_not_inflated_by_reviews<br>T-CATALOG-004-FUNC-003 → test_r4_closed_store_only_is_sold_out<br>T-CATALOG-004-FUNC-004 → test_r4_zero_stock_is_sold_out_and_one_is_one | R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | `catalog/models.py:Product.rating_summary`(공용) · `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-005-FUNC-001 → test_r5_average_excludes_hidden_and_rounds_half_up<br>T-CATALOG-005-FUNC-002 → test_r5_no_visible_review_is_no_review<br>T-CATALOG-005-FUNC-003 → test_r5_single_review_shows_one_decimal | R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | `templates/catalog/product_list.html` | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_detail_page | R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | `catalog/views.py:product_list` · `catalog/models.py:Product`(공용) | T-CATALOG-007-FUNC-001 → test_r7_stock_change_shows_on_next_request<br>T-CATALOG-007-FUNC-002 → test_r7_review_change_shows_on_next_request | R7 |
| F-CATALOG-008 | 종류를 고르면 그 종류의 판매 중 상품만 보인다 | `catalog/views.py:product_list` | T-CATALOG-008-FUNC-001 → test_c1_category_filter_shows_only_that_category | C1 |
| F-CATALOG-009 | 목록의 종류 칸에 그 상품의 종류 이름이 보인다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-009-FUNC-001 → test_c2_category_column_shows_category_name | C2 |
| F-CATALOG-010 | 상품 상세의 별점도 목록과 같게 보인다 | `catalog/models.py:Product.rating_summary`(공용) · `catalog/shop_views.py:product_detail` · `templates/catalog/product_detail.html` | T-CATALOG-010-FUNC-001 → test_c3_detail_rating_matches_list<br>T-CATALOG-010-FUNC-002 → test_c3_detail_without_review_shows_no_review | C3 |
| F-CATALOG-011 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | `catalog/views.py:product_list` · `catalog/models.py:Product`(공용) · `templates/catalog/product_list.html` | T-CATALOG-011-PERF-001 → test_g1_query_count_does_not_grow_with_product_count | G1 |

- 번호는 검증 기준(`harness/CONTRACT-1.md`) 「지킬 기능」 표 R1~R7 · C1~C3 순서 다음 「재현 테스트」 표 G1 순서다.
- G1은 재현 테스트 표에 있지만 쿼리 수를 재는 검사라 TYPE을 `PERF`로 했다(`REG`로 보면 ID를 바꾸지 말고 이 줄만 고친다).

## 문제 2 — 회원가 (PRICING)

번호는 `harness/CONTRACT-2.md`의 「지킬 기능」 표(P1~P4 · O1) 다음 「재현 테스트」 표(C1 · G1 · G2) 순서다. 테스트 칸은 ID를 맞추는 요청에서 채운다. 원인 분석: `notes/analysis-2.md`. 추천 방법 A의 **수정 대상**: `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html`.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/templatetags/member.py:member_price` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `templates/catalog/product_list.html:22` | T-PRICING-001-FUNC-001 → test_p1_basic_tier_sees_list_price_everywhere | P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | `catalog/templatetags/member.py:member_price` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` | T-PRICING-002-FUNC-001 → test_p2_gold_price_drops_remainder_on_every_screen | P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/templatetags/member.py:unit_price` | T-PRICING-003-FUNC-001 → test_p3_two_lines_and_total_in_cart_and_order<br>T-PRICING-003-FUNC-002 → test_p3_gold_order_amount_is_unit_times_quantity | P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `catalog/context_processors.py:member`(공용) · `templates/partials/header_extra.html`(공용) · `catalog/templatetags/member.py:discount_rate` | T-PRICING-004-FUNC-001 → test_p4_banner_shows_applied_rate_only_for_gold | P4 |
| F-PRICING-005 | 주문하면 주문과 줄이 저장되고 장바구니가 비워진다 | `catalog/shop_views.py:order_create` · `catalog/templatetags/member.py:unit_price` · `catalog/models.py:Order · OrderLine`(공용) | T-PRICING-005-FUNC-001 → test_o1_order_saves_order_lines_and_empties_cart<br>T-PRICING-005-FUNC-002 → test_o1_empty_cart_creates_no_order | O1 |
| F-PRICING-006 | 장바구니 단가도 상세 화면의 회원가와 같다 | `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:product_detail` · `catalog/templatetags/member.py:unit_price` | T-PRICING-006-REG-001 → test_c1_cart_unit_equals_detail_member_price | C1 |
| F-PRICING-007 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | `catalog/templatetags/member.py:member_price · unit_price · discount_rate` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/context_processors.py:member`(공용) · `templates/partials/header_extra.html`(공용) | T-PRICING-007-REG-001 → test_g1_discount_setting_change_reaches_every_screen | G1 |
| F-PRICING-008 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | `catalog/templatetags/member.py` · `catalog/shop_views.py` · `catalog/context_processors.py`(공용) · `templates/partials/header_extra.html`(공용) | T-PRICING-008-REG-001 → test_g2_discount_rate_is_read_in_one_place_without_literals | G2 |

- TYPE 제안: C1 · G1 · G2는 재현 표의 `REG`다(G2는 코드를 읽는 검사라 `PERF`가 아니다).
- 이 수정은 공용 파일 두 개(`context_processors.py` · `header_extra.html`)를 바꾸므로, 선별 규칙에 따라 문제 2를 고칠 때는 테스트를 전부 돌린다.

## 문제 3 — 픽업 예약 (PICKUP)

번호는 `harness/CONTRACT-3.md`의 「지킬 기능」 표(OK · NOSAVE · RP1~RP6 · SCOPE · DAY · PRIO) 다음 「재현 테스트」 표(C1 · C2) 순서다. 코드는 모두 `reservations/views.py:reservation_new` 안이고 공용 파일은 없다. 원인 분석: `notes/analysis-3.md`. 추천 방법 A의 **수정 대상**: `reservations/views.py`(휴무 요일 판단 51줄 · 이미 예약 합계 65-68줄).

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | `reservations/views.py:reservation_new`(76-88줄) · `reservations/models.py:Reservation · Notification` · `templates/reservations/done.html` | T-PICKUP-001-FUNC-001 → test_ok_accepted_saves_one_reservation_and_one_notification | OK |
| F-PICKUP-002 | 거절하면 아무것도 저장하지 않는다 | `reservations/views.py:reservation_new`(76-79줄) | T-PICKUP-002-FUNC-001 → test_nosave_rejections_store_nothing<br>T-PICKUP-002-FUNC-002 → test_nosave_over_limit_keeps_only_the_earlier_reservation | NOSAVE |
| F-PICKUP-003 | 휴무가 아닌 요일(화~토)은 받는다 | `reservations/views.py:reservation_new`(51-52줄) · `reservations/models.py:PickupSetting.closed_weekday` | T-PICKUP-003-FUNC-001 → test_rp1_tuesday_to_saturday_accepted | RP1 |
| F-PICKUP-004 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new`(54-59줄) | T-PICKUP-004-FUNC-001 → test_rp2_boundaries<br>T-PICKUP-004-FUNC-002 → test_rp2_message_uses_the_store_hours | RP2 |
| F-PICKUP-005 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new`(60-61줄) | T-PICKUP-005-FUNC-001 → test_rp3_two_hours_boundary | RP3 |
| F-PICKUP-006 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new`(49-50줄) | T-PICKUP-006-FUNC-001 → test_rp4_seven_day_boundary | RP4 |
| F-PICKUP-007 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new`(47-48줄) | T-PICKUP-007-FUNC-001 → test_rp5_quantity_boundaries | RP5 |
| F-PICKUP-008 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | `reservations/views.py:reservation_new`(62-74줄) · `reservations/models.py:DailyCapacity` | T-PICKUP-008-FUNC-001 → test_rp6_same_time_over_limit_rejected_exact_fill_accepted<br>T-PICKUP-008-FUNC-002 → test_rp6_default_limit_20_without_capacity_row | RP6 |
| F-PICKUP-009 | 한도는 같은 매장 · 같은 상품의 예약만 센다 | `reservations/views.py:reservation_new`(65-72줄) | T-PICKUP-009-FUNC-001 → test_scope_other_product_and_other_store_not_counted<br>T-PICKUP-009-FUNC-002 → test_scope_capacity_row_of_other_store_not_used | SCOPE |
| F-PICKUP-010 | 다른 날의 예약은 세지 않는다 | `reservations/views.py:reservation_new`(65-72줄) | T-PICKUP-010-FUNC-001 → test_day_other_days_not_counted | DAY |
| F-PICKUP-011 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new`(47 → 49 → 51 → 58 → 60 → 73줄의 if/elif 순서) | T-PICKUP-011-FUNC-001 → test_prio_highest_priority_message_only | PRIO |
| F-PICKUP-012 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | `reservations/views.py:reservation_new`(51-52줄) · `reservations/models.py:PickupSetting.closed_weekday` | T-PICKUP-012-REG-001 → test_c1_monday_rejected_sunday_accepted<br>T-PICKUP-012-REG-002 → test_c1_other_stores_closed_weekdays<br>T-PICKUP-012-REG-003 → test_c1_closed_message_comes_before_hours_and_limit | C1 |
| F-PICKUP-013 | 하루 한도는 시각이 달라도 그날 합계로 센다 | `reservations/views.py:reservation_new`(65-72줄) | T-PICKUP-013-REG-001 → test_c2_limit_counts_the_whole_day<br>T-PICKUP-013-REG-002 → test_c2_other_store_same_day_not_counted | C2 |

- 주의: `notes/keep-3.md`의 `F-PICKUP-NNN`(예: RP1 = 008 · NOSAVE = 011 · C1 = 012 · 013 · C2 = 014)은 체크리스트를 쓸 때 담당이 붙인 임시 번호라 이 표와 다르다. 이 표가 「이름 규칙」(CONTRACT 표 순서)대로다. `keep-3.md`와 `keep-2.md`의 ID 줄은 ID를 맞추는 요청에서 이 표에 맞춘다.

## 공용 파일

모든 화면이 실행하는 파일이다. 이 파일 중 하나라도 바뀌면 영향 범위를 가를 수 없다.

| 파일 | 왜 공용인가 |
|---|---|
| `bakery/settings.py` | 모든 요청이 읽는 설정(할인율 · 예약 규칙 · 템플릿 컨텍스트) |
| `bakery/urls.py` | 모든 주소를 연결한다(`catalog.urls` · `reservations.urls` 포함) |
| `catalog/urls.py` | `bakery/urls.py`가 포함하는 주소 묶음 |
| `catalog/models.py` | 상품 · 매장 · 재고 · 리뷰 · 주문 모델. 모든 앱이 불러 쓴다 |
| `catalog/context_processors.py` | `settings.py:43`에 등록되어 모든 템플릿에 값을 넣는다 |
| `templates/base.html` | 모든 화면 템플릿이 상속한다 |
| `templates/partials/header_extra.html` | `base.html:57`이 모든 화면에 넣는다(헤더 배너 · 등급 선택) |
| `templates/partials/nav_extra.html` | `base.html:55`가 모든 화면에 넣는다 |
