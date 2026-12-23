"""문제 2 회원가 — 재현 테스트. 고치기 전에는 실패가 정상, 고친 뒤 통과해야 한다.

기대값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import follow_report, source_report


class MemberPriceProblemTest(TestCase):
    def setUp(self):
        make_product("호두 깜빠뉴", make_category("식빵·하드빵", "bread"), price=4350, slug="walnut-campagne")

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_matches_detail(self):
        # Given: setUp의 호두 깜빠뉴(정가 4,350원)
        seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")  # When
        self.assertEqual(  # Then
            (seen["detail"], seen["cart_unit"], seen["cart_total"], seen["order_total"]),
            ("3,910원", "3,910원", "7,820원", "7,820원"),
        )

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_screens_follow_setting(self):
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):  # Given
            seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")  # When
        for screen, (follows, shown) in follow_report(seen).items():  # Then
            with self.subTest(screen=screen):
                self.assertTrue(follows, f"{screen}: 15%를 따르지 않는다({shown})")

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_rate_has_single_source(self):
        # Given: 지금의 화면 코드
        report = source_report()  # When
        self.assertEqual((len(report["setting_reads"]), report["literals"]), (1, []))  # Then
