"""문제 1 회귀 테스트: 상품 목록 화면이 고치기 전후에 같은 값을 보여 주는지 확인한다.

기대값은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않았다.
데이터는 notes/keep-1.md 「정답 데이터셋」(입력 → 정답)대로 작게 만든다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

# 상품 상세 화면의 리뷰 제목 옆 별점(<h2>리뷰 <span>…</span>)
DETAIL_RATING = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


def list_rows(client, url="/products/"):
    return read_rows(client.get(url).content)


def detail_rating(client, slug):
    html = client.get(f"/products/{slug}/").content.decode("utf-8")
    found = DETAIL_RATING.search(html)
    return " ".join(found.group(1).split()) if found else None


class ListFeaturesTest(TestCase):
    # 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products_are_listed(self):
        cake = make_category("케이크", "cake", 1)
        for i in range(5):
            make_product(f"판매 상품 {i}", cake)
        make_product("중지 상품", cake, is_active=False)
        rows = list_rows(self.client)
        self.assertEqual(len(rows), 5, f"판매 중 5개 + 판매 중지 1개 → 기대 5줄, 실제 {len(rows)}줄")
        self.assertNotIn("중지 상품", names(rows))

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_ordered_by_category_then_name(self):
        bread = make_category("식빵", "bread", 2)  # 일부러 종류 순서 2를 먼저 등록
        cake = make_category("케이크", "cake", 1)
        make_product("우유 식빵", bread)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        self.assertEqual(names(list_rows(self.client)), ["녹차 롤", "호두 롤", "우유 식빵"])

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_order_beats_name_order(self):
        # 이름순으로는 「가」가 먼저이지만 종류 순서가 뒤인 상품은 뒤에 나온다
        late = make_category("나중 종류", "late", 2)
        early = make_category("먼저 종류", "early", 1)
        make_product("가 상품", late)
        make_product("하 상품", early)
        self.assertEqual(names(list_rows(self.client)), ["하 상품", "가 상품"])

    # 종류를 고르면 그 종류의 판매 중 상품만 보인다
    def test_c1_category_filter_shows_only_that_category(self):
        cake = make_category("케이크", "cake", 1)
        bread = make_category("식빵", "bread", 2)
        make_product("녹차 롤", cake)
        make_product("호두 롤", cake)
        make_product("우유 식빵", bread)
        make_product("중지 케이크", cake, is_active=False)
        rows = list_rows(self.client, "/products/?category=cake")
        self.assertEqual(names(rows), ["녹차 롤", "호두 롤"], "케이크를 고르면 케이크 판매 중 상품 2줄만 보여야 한다")

    # 목록의 종류 칸에 그 상품의 종류 이름이 보인다
    def test_c2_category_column_shows_category_name(self):
        cake = make_category("케이크", "cake", 1)
        bread = make_category("식빵", "bread", 2)
        make_product("녹차 롤", cake)
        make_product("우유 식빵", bread)
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["녹차 롤"]["category"], "케이크")
        self.assertEqual(rows["우유 식빵"]["category"], "식빵")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_three_ingredients_show_all_without_rest(self):
        cake = make_category("케이크", "cake", 1)
        make_product("재료 셋", cake, ingredients=["버터", "달걀", "밀가루"])
        self.assertEqual(list_rows(self.client)[0]["ingredients"], "달걀, 밀가루, 버터")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_four_ingredients_show_three_and_rest_one(self):
        cake = make_category("케이크", "cake", 1)
        make_product("재료 넷", cake, ingredients=["설탕", "버터", "달걀", "밀가루"])
        self.assertEqual(list_rows(self.client)[0]["ingredients"], "달걀, 밀가루, 버터 외 1개")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_five_ingredients_sorted_by_name(self):
        cake = make_category("케이크", "cake", 1)
        make_product("재료 다섯", cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])  # 이름순과 다르게 등록
        self.assertEqual(list_rows(self.client)[0]["ingredients"], "달걀, 밀가루, 버터 외 2개")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_no_ingredients_show_empty(self):
        cake = make_category("케이크", "cake", 1)
        make_product("재료 없음", cake)
        self.assertEqual(list_rows(self.client)[0]["ingredients"], "")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_sums_only_open_stores(self):
        cake = make_category("케이크", "cake", 1)
        main, gangnam, suwon = make_store("본점"), make_store("강남점"), make_store("수원점", is_open=False)
        make_product("재고 상품", cake, stocks=[(main, 3), (gangnam, 4), (suwon, 10)])
        self.assertEqual(list_rows(self.client)[0]["stock"], "7개", "영업 3 + 4, 휴업 10은 빼므로 「7개」")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_stock_not_inflated_by_reviews(self):
        # 재고와 리뷰가 함께 있는 상품: 재고와 리뷰를 한 쿼리에 합치면 합계가 리뷰 수만큼 부풀어 오른다
        cake = make_category("케이크", "cake", 1)
        main, gangnam, suwon = make_store("본점"), make_store("강남점"), make_store("수원점", is_open=False)
        make_product("재고와 리뷰", cake, stocks=[(main, 3), (gangnam, 4), (suwon, 10)], reviews=[4, 5, (1, True)])
        self.assertEqual(list_rows(self.client)[0]["stock"], "7개", "리뷰 3개가 있어도 재고 합계는 3 + 4 = 「7개」")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_closed_store_only_is_sold_out(self):
        cake = make_category("케이크", "cake", 1)
        closed = make_store("휴업점", is_open=False)
        make_product("휴업 재고만", cake, stocks=[(closed, 5)])
        self.assertEqual(list_rows(self.client)[0]["stock"], "품절")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_zero_stock_is_sold_out_and_one_is_one(self):
        cake = make_category("케이크", "cake", 1)
        store = make_store("본점")
        make_product("재고 0", cake, stocks=[(store, 0)])
        make_product("재고 1", cake, stocks=[(store, 1)])
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["재고 0"]["stock"], "품절")
        self.assertEqual(rows["재고 1"]["stock"], "1개")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_average_excludes_hidden_and_rounds_half_up(self):
        cake = make_category("케이크", "cake", 1)
        make_product("별점 상품", cake, reviews=[4, 4, 5, 4, (1, True)])  # 평균 4.25
        self.assertEqual(list_rows(self.client)[0]["rating"], "4.3 (4)", "4.25는 학교식 반올림으로 4.3")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_no_visible_review_is_no_review(self):
        cake = make_category("케이크", "cake", 1)
        make_product("리뷰 없음", cake)
        make_product("숨김만", cake, reviews=[(1, True)])
        rows = by_name(list_rows(self.client))
        self.assertEqual(rows["리뷰 없음"]["rating"], "리뷰 없음")
        self.assertEqual(rows["숨김만"]["rating"], "리뷰 없음")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_single_review_shows_one_decimal(self):
        cake = make_category("케이크", "cake", 1)
        make_product("리뷰 하나", cake, reviews=[5])
        self.assertEqual(list_rows(self.client)[0]["rating"], "5.0 (1)")

    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail_page(self):
        cake = make_category("케이크", "cake", 1)
        make_product("링크 상품", cake, slug="cake-001")
        row = list_rows(self.client)[0]
        self.assertEqual(row["href"], "/products/cake-001/")
        self.assertEqual(self.client.get(row["href"]).status_code, 200)

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_stock_change_shows_on_next_request(self):
        cake = make_category("케이크", "cake", 1)
        main, gangnam = make_store("본점"), make_store("강남점")
        make_product("재고 변경", cake, stocks=[(main, 3), (gangnam, 4)])
        self.assertEqual(list_rows(self.client)[0]["stock"], "7개")
        Stock.objects.filter(store=main).update(quantity=8)
        self.assertEqual(list_rows(self.client)[0]["stock"], "12개", "본점 3 → 8로 바꾼 뒤 새로 고침하면 8 + 4 = 「12개」")

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_review_change_shows_on_next_request(self):
        cake = make_category("케이크", "cake", 1)
        product = make_product("리뷰 변경", cake, reviews=[5])
        self.assertEqual(list_rows(self.client)[0]["rating"], "5.0 (1)")
        Review.objects.create(product=product, rating=4)
        self.assertEqual(list_rows(self.client)[0]["rating"], "4.5 (2)")


class DetailFeaturesTest(TestCase):
    # 상품 상세의 별점도 목록과 같게 보인다
    def test_c3_detail_rating_matches_list(self):
        cake = make_category("케이크", "cake", 1)
        product = make_product("상세 별점", cake, reviews=[4, 4, 5, 4, (1, True)])
        self.assertEqual(detail_rating(self.client, product.slug), "4.3 (4)")
        self.assertEqual(list_rows(self.client)[0]["rating"], "4.3 (4)")

    # 상품 상세의 별점도 목록과 같게 보인다
    def test_c3_detail_without_review_shows_no_review(self):
        cake = make_category("케이크", "cake", 1)
        product = make_product("상세 리뷰 없음", cake)
        self.assertEqual(detail_rating(self.client, product.slug), "리뷰 없음")
