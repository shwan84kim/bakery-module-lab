"""문제 2 회귀 테스트: 회원가가 고치기 전후에 같은 금액을 보여 주는지 확인한다.

기대 금액은 업무 규칙(docs/rules-2.md P1~P4)으로 계산한 값이다. 지금 화면 값을 베끼지 않았다.
데이터는 notes/keep-2.md 「정답 데이터셋」(입력 → 정답) 한 줄이 subTest 한 행이다.
(4,350원 골드의 장바구니 단가는 지금 틀리게 나오는 이번 문제라 재현 테스트 C1이 맡는다.
 그래서 4,350원 골드는 목록 · 상세 · 주문만 확인하고, 장바구니는 5,000원 · 2,990원으로 확인한다.)
"""

from django.test import TestCase

from catalog.models import Order, OrderLine
from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier

ALL_SCREENS = ("list", "detail", "cart_unit", "cart_line", "cart_total", "order_unit", "order_total")
BANNER_URLS = ("/", "/products/", "/products/walnut-campagne/", "/cart/")


def buy_lines(client, tier, items):
    """등급을 고르고 [(slug, 수량), …]을 담아 장바구니 화면과 주문 완료 화면의 HTML을 돌려준다(제공 도구에 없는 두 줄 주문)."""
    set_tier(client, tier)
    client.post("/cart/clear/")
    for slug, quantity in items:
        client.post(f"/cart/add/{slug}/", {"quantity": quantity})
    cart = client.get("/cart/").content.decode("utf-8")
    done = client.post("/order/", follow=True).content.decode("utf-8")
    return cart, done


class PricingFeaturesTest(TestCase):
    def setUp(self):
        self.cake = make_category("케이크", "cake", 1)

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_tier_sees_list_price_everywhere(self):
        # (정가, 등급, 수량, 화면별 정답) — 정답 데이터셋 한 줄이 한 행
        rows = (
            (4350, "basic", 1, {s: "4,350원" for s in ALL_SCREENS}),
            (2995, "basic", 1, {s: "2,995원" for s in ALL_SCREENS}),  # 10원 버림을 일반에 적용하지 않는다
            (4350, "basic", 2, {s: "8,700원" for s in ("cart_line", "cart_total", "order_total")}),
        )
        for index, (price, tier, quantity, expected) in enumerate(rows):
            with self.subTest(price=price, tier=tier, quantity=quantity):
                make_product("호두 깜빠뉴", self.cake, price=price, slug=f"p1-{index}")  # Given
                seen = screen_prices(self.client, f"p1-{index}", quantity=quantity, tier=tier)  # When
                for screen, value in expected.items():  # Then
                    self.assertEqual(seen[screen], value, f"{tier} {price:,}원 × {quantity}개, {screen} 화면 → 기대 {value}, 실제 {seen[screen]}")
                if tier == "basic":
                    self.assertEqual(seen["banner"], "", "일반 등급에는 할인 배너가 없다")

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_drops_remainder_on_every_screen(self):
        # (정가, 회원가, 확인할 화면) — 4,350원의 장바구니 단가는 재현 테스트 C1이 맡는다
        rows = (
            (4350, "3,910원", ("list", "detail", "order_unit")),  # 4,350 × 90 ÷ 100 = 3,915 → 3,910원
            (5000, "4,500원", ALL_SCREENS),  # 끝자리가 없다
            (2990, "2,690원", ALL_SCREENS),  # 2,990 × 90 ÷ 100 = 2,691 → 2,690원
        )
        for price, expected, screens in rows:
            with self.subTest(price=price):
                make_product("골드 상품", self.cake, price=price, slug=f"p2-{price}")  # Given
                seen = screen_prices(self.client, f"p2-{price}", quantity=1, tier="gold")  # When
                for screen in screens:  # Then
                    self.assertEqual(seen[screen], expected, f"골드 {price:,}원 상품, {screen} 화면 → 기대 {expected}, 실제 {seen[screen]}")

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_two_lines_and_total_in_cart_and_order(self):
        # (등급, 둘째 상품 정가, 줄 금액 둘, 합계)
        rows = (
            ("gold", 2990, ("13,500원", "5,380원"), "18,880원"),  # 4,500 × 3 · 2,690 × 2
            ("basic", 2995, ("15,000원", "5,990원"), "20,990원"),
        )
        for tier, second_price, lines, total in rows:
            with self.subTest(tier=tier):
                make_product("통밀 식빵", self.cake, price=5000, slug=f"round-{tier}")  # Given
                make_product("우유 롤", self.cake, price=second_price, slug=f"odd-{tier}")
                cart, done = buy_lines(self.client, tier, [(f"round-{tier}", 3), (f"odd-{tier}", 2)])  # When
                for screen, html in (("장바구니", cart), ("주문 완료", done)):  # Then
                    shown = {r["slug"]: r["line_total"] for r in _rows(html, "data-line")}
                    self.assertEqual(shown, {f"round-{tier}": lines[0], f"odd-{tier}": lines[1]}, f"{tier} {screen} 줄 금액")
                self.assertEqual(_text(cart, "cart-total"), total, f"{tier} 장바구니 합계")
                self.assertEqual(_text(done, "order-total"), total, f"{tier} 주문 완료 합계")

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-002
    def test_p3_gold_order_amount_is_unit_times_quantity(self):
        # (정가·수량 줄들, 주문 화면의 주문 금액, 저장된 주문 금액) — 입력은 정가다
        rows = (
            (((4350, 2),), "7,820원", 7820),  # 3,910 × 2
            (((4350, 2), (5000, 1)), "12,320원", 12320),  # 7,820 + 4,500
        )
        for index, (lines, expected, saved) in enumerate(rows):
            with self.subTest(lines=lines):
                items = []
                for n, (price, quantity) in enumerate(lines):  # Given
                    make_product("호두 깜빠뉴", self.cake, price=price, slug=f"p3-{index}-{n}")
                    items.append((f"p3-{index}-{n}", quantity))
                _, done = buy_lines(self.client, "gold", items)  # When
                self.assertEqual(_text(done, "order-total"), expected, f"골드 {lines} → 기대 {expected}, 실제 {_text(done, 'order-total')}")  # Then
                self.assertEqual(Order.objects.latest("id").total, saved, "저장된 주문 금액(원)")

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_shows_applied_rate_only_for_gold(self):
        make_product("호두 깜빠뉴", self.cake, price=4350, slug="walnut-campagne")  # Given
        for tier, expected in (("gold", "골드 회원 10% 할인"), ("basic", "")):  # 설정 골드 10% · 일반은 배너 없음
            with self.subTest(tier=tier):
                set_tier(self.client, tier)
                pages = {url: self.client.get(url).content.decode("utf-8") for url in BANNER_URLS}  # When
                self.client.post("/cart/clear/")
                self.client.post("/cart/add/walnut-campagne/", {"quantity": 1})
                pages["주문 완료"] = self.client.post("/order/", follow=True).content.decode("utf-8")
                for screen, html in pages.items():  # Then
                    self.assertEqual(_text(html, "member-banner"), expected, f"{tier} 등급 {screen} 화면의 배너")

    # 기능: 주문하면 주문과 줄이 저장되고 장바구니가 비워진다 (O1) · F-PRICING-005 · T-PRICING-005-FUNC-001
    def test_o1_order_saves_order_lines_and_empties_cart(self):
        make_product("통밀 식빵", self.cake, price=5000, slug="round-ten")  # Given: 골드, 5,000원 × 3 + 2,990원 × 2
        make_product("우유 롤", self.cake, price=2990, slug="odd-ones")
        buy_lines(self.client, "gold", [("round-ten", 3), ("odd-ones", 2)])  # When
        order = Order.objects.get()  # Then
        self.assertEqual((order.tier, order.total), ("gold", 18880), "주문 1건의 등급 · 금액(원)")
        saved = {line.product.slug: (line.quantity, line.unit_price, line.line_total) for line in OrderLine.objects.filter(order=order)}
        self.assertEqual(saved, {"round-ten": (3, 4500, 13500), "odd-ones": (2, 2690, 5380)}, "저장된 줄(수량, 단가, 줄 금액)")
        self.assertIn("장바구니가 비어 있습니다", self.client.get("/cart/").content.decode("utf-8"), "주문 뒤 장바구니는 비어 있다")

    # 기능: 주문하면 주문과 줄이 저장되고 장바구니가 비워진다 (O1) · F-PRICING-005 · T-PRICING-005-FUNC-002
    def test_o1_empty_cart_creates_no_order(self):
        set_tier(self.client, "gold")  # Given: 장바구니가 빈 채로
        self.client.post("/cart/clear/")
        response = self.client.post("/order/")  # When
        self.assertEqual((response.status_code, response["Location"]), (302, "/cart/"), "장바구니 화면으로 돌아간다")  # Then
        self.assertEqual(Order.objects.count(), 0, "주문 0건")
