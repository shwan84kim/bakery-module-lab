"""문제 1 재현 테스트: 목록을 여는 쿼리 수가 상품 수에 따라 늘어나는 문제를 재현한다.

고치기 전에는 실패하는 것이 정상이고, 고친 뒤에는 통과해야 한다.
"""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_category, make_products, make_store

QUERY_LIMIT = 8  # 완료 조건: 상품 수와 무관하게 이 개수 이하


class ListQueryCountTest(TestCase):
    def _queries_for_list(self):
        with CaptureQueriesContext(connection) as captured:
            response = self.client.get("/products/")
        self.assertEqual(response.status_code, 200)
        return len(captured.captured_queries)

    # 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_does_not_grow_with_product_count(self):
        category = make_category("대량", "bulk", display_order=1)
        stores = [make_store(), make_store(), make_store(is_open=False)]
        make_products(5, category, stores)
        small = self._queries_for_list()
        make_products(20, category, stores)  # 합계 25개
        large = self._queries_for_list()
        self.assertEqual(
            small, large,
            f"상품 5개 → 쿼리 {small}개, 상품 25개 → 쿼리 {large}개({large - small}개 증가)",
        )
        self.assertLessEqual(large, QUERY_LIMIT, f"상품 25개 → 쿼리 {large}개(기준 {QUERY_LIMIT}개 이하)")
