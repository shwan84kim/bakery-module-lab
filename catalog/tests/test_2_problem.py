"""문제 2 재현 테스트: 골드 회원 금액이 화면마다 다르다.

고치기 전에는 실패가 정상이다(알려진 버그). 고친 뒤에는 통과해야 한다.
기대 금액은 업무 규칙(docs/rules-2.md)으로 계산한 값이다: 4,350 × 90 ÷ 100 = 3,915 → 10원 미만 버림 3,910원.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class MemberPriceProblemTest(TestCase):
    def setUp(self):
        make_product("호두 깜빠뉴", make_category("케이크", "cake", 1), price=4350, slug="walnut-campagne")

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_c1_cart_unit_equals_detail_member_price(self):
        for quantity in (2,):  # 골드, 호두 깜빠뉴(4,350원) 2개
            with self.subTest(quantity=quantity):
                seen = screen_prices(self.client, "walnut-campagne", quantity=quantity, tier="gold")  # Given · When
                self.assertEqual(seen["detail"], "3,910원", f"규칙값(4,350 × 90 ÷ 100 = 3,915 → 3,910원), 상세 회원가 {seen['detail']}")  # Then
                self.assertEqual(seen["cart_unit"], seen["detail"], f"장바구니 단가 {seen['cart_unit']} ≠ 상세 회원가 {seen['detail']}")
                self.assertEqual(seen["cart_total"], seen["order_total"], f"장바구니 합계 {seen['cart_total']} ≠ 주문 금액 {seen['order_total']}")

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g1_discount_setting_change_reaches_every_screen(self):
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):  # Given: 할인율 15%
            seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")  # When
        report = follow_report(seen)  # Then: 기대 3,690원 · 「골드 회원 15% 할인」
        following = sum(ok for ok, _ in report.values())
        self.assertEqual(following, len(report), f"설정 반영 화면 {following}개/{len(report)}개 — {describe_follow(report)}")

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-008 · T-PRICING-008-REG-001
    def test_g2_discount_rate_is_read_in_one_place_without_literals(self):
        found = source_report()  # Given · When: 화면 코드(뷰 · 템플릿)를 읽는다
        self.assertEqual(  # Then
            (len(found["setting_reads"]), len(found["literals"])), (1, 0),
            f"설정 참조 {len(found['setting_reads'])}곳 {found['setting_reads']}, 하드코딩 {len(found['literals'])}곳 {found['literals']}",
        )
