"""문제 2 회원가 — 지킬 기능(회귀 테스트). 고치기 전후 모두 통과해야 한다.

기대값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다.
장바구니의 끝자리가 있는 정가(4,350원)는 지금 틀린 값이라 재현 테스트(test_2_problem.py)가 맡는다.
"""

from django.test import TestCase

from catalog.models import Order
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pricing_flow import _rows, screen_prices, set_tier
from reservations.tests.flow import frozen_now, make_pickup_store


class MemberPriceFeatureTest(TestCase):
    def setUp(self):
        self.bread = make_category("식빵·하드빵", "bread")

    def product(self, price):
        return make_product(f"빵 {price}", self.bread, price=price).slug

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_tier_sees_list_price(self):
        screens = ("list", "detail", "cart_unit", "order_unit")
        gold_screens = ("list", "detail", "order_unit")  # 장바구니는 C1
        for tier, price, quantity, keys, expected in [
            ("basic", 4350, 1, screens, {"list": "4,350원", "detail": "4,350원", "cart_unit": "4,350원", "order_unit": "4,350원"}),
            ("gold", 4350, 1, gold_screens, {"list": "3,910원", "detail": "3,910원", "order_unit": "3,910원"}),
            ("basic", 2995, 3, screens + ("cart_line", "order_total", "banner"),
             {"list": "2,995원", "detail": "2,995원", "cart_unit": "2,995원", "order_unit": "2,995원",
              "cart_line": "8,985원", "order_total": "8,985원", "banner": ""}),
        ]:
            with self.subTest(tier=tier, price=price):
                slug = self.product(price)  # Given
                seen = screen_prices(self.client, slug, quantity=quantity, tier=tier)  # When
                self.assertEqual({key: seen[key] for key in keys}, expected)  # Then

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_member_price(self):
        for price, expected, keys in [
            (4350, "3,910원", ("list", "detail", "order_unit")),  # 장바구니는 C1
            (5000, "4,500원", ("list", "detail", "cart_unit", "order_unit")),
        ]:
            with self.subTest(price=price):
                slug = self.product(price)  # Given
                seen = screen_prices(self.client, slug, tier="gold")  # When
                self.assertEqual({key: seen[key] for key in keys}, dict.fromkeys(keys, expected))  # Then

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_amounts_and_total(self):
        set_tier(self.client, "gold")
        for screen, items, lines, total in [
            ("order", [(4350, 2)], ["7,820원"], "7,820원"),
            ("order", [(4350, 2), (5000, 1)], ["4,500원", "7,820원"], "12,320원"),
            ("cart", [(5000, 2), (3000, 1)], ["2,700원", "9,000원"], "11,700원"),
        ]:
            with self.subTest(screen=screen, items=items):
                self.client.post("/cart/clear/")  # Given
                for price, quantity in items:
                    self.client.post(f"/cart/add/{self.product(price)}/", {"quantity": quantity})
                if screen == "order":  # When
                    response = self.client.post("/order/", follow=True)
                else:
                    response = self.client.get("/cart/")
                rows = _rows(response.content.decode("utf-8"), "data-line")
                self.assertEqual(sorted(row["line_total"] for row in rows), lines)  # Then
                self.assertContains(response, f'id="{screen}-total">{total}<')

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_shows_applied_rate(self):
        slug = self.product(4350)  # Given
        seen = screen_prices(self.client, slug, tier="gold")  # When
        self.assertEqual(seen["banner"], "골드 회원 10% 할인")  # Then

    # 기능: 주문하면 화면의 금액이 저장되고 장바구니가 비워진다 (P5) · F-PRICING-009 · T-PRICING-009-FUNC-001
    def test_p5_order_is_saved_and_cart_emptied(self):
        slug = self.product(5000)  # Given
        screen_prices(self.client, slug, quantity=2, tier="gold")  # When
        cart = self.client.get("/cart/")
        saved = list(Order.objects.values_list("total", "lines__unit_price", "lines__quantity", "lines__line_total"))
        self.assertEqual(saved, [(9000, 4500, 2, 9000)])  # Then
        self.assertContains(cart, "장바구니가 비어 있습니다.")

    # 기능: 상품 상세에 재료 · 영업 매장 재고 · 리뷰가 보인다 (P6) · F-COMMON-001 · T-COMMON-001-FUNC-001
    def test_p6_detail_shows_ingredients_stock_reviews(self):
        opened, closed = make_store("본점"), make_store("수원점", is_open=False)  # Given
        product = make_product("호두 파운드", self.bread, ingredients=["호두", "밀가루"],
                               stocks=[(opened, 3), (closed, 10)], reviews=[4, 5, (1, True)])
        response = self.client.get(f"/products/{product.slug}/")  # When
        for text in ["재료: 밀가루, 호두", "본점: 3개", "4.5 (2)", "★4", "★5"]:  # Then
            with self.subTest(text=text):
                self.assertContains(response, text)
        for text in ["수원점", "★1"]:
            with self.subTest(hidden=text):
                self.assertNotContains(response, text)

    # 기능: 모든 화면이 머리글의 회원 등급 선택과 함께 열린다 (P7) · F-COMMON-002 · T-COMMON-002-FUNC-001
    def test_p7_every_screen_opens_with_tier_select(self):
        slug = self.product(5000)  # Given
        store = make_pickup_store("본점")
        set_tier(self.client, "gold")
        self.client.post(f"/cart/add/{slug}/", {"quantity": 1})
        with frozen_now("2026-12-01 14:00"):  # When
            screens = {url: self.client.get(url) for url in ["/", "/products/", f"/products/{slug}/", "/cart/", "/reservations/new/"]}
            screens["주문 완료"] = self.client.post("/order/", follow=True)
            screens["예약 완료"] = self.client.post("/reservations/new/", {
                "store": store.pk, "product": slug, "quantity": 1, "pickup_date": "2026-12-02", "pickup_time": "11:00"})
        self.assertContains(screens["예약 완료"], "예약 완료: 확인 번호")  # Then
        for name, response in screens.items():
            with self.subTest(screen=name):
                self.assertContains(response, "회원 등급")
                self.assertContains(response, '<option value="gold" selected>')
