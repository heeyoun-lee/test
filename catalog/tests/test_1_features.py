"""문제 1 상품 목록 — 지킬 기능(회귀 테스트). 고치기 전후 모두 통과해야 한다.

기대값은 업무 규칙(docs/rules-1.md, 회원가는 docs/rules-2.md)으로 계산한 값이다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows


class ListTestCase(TestCase):
    def setUp(self):
        self.cake = make_category("케이크", "cake", display_order=1)
        self.open1 = make_store("본점")
        self.open2 = make_store("강남점")
        self.closed = make_store("수원점", is_open=False)

    def page(self, url="/products/"):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        return response.content.decode("utf-8")

    def rows(self, url="/products/"):
        return read_rows(self.page(url))

    def detail_rating(self, product):
        """상품 상세의 리뷰 머리(「리뷰 …」)에 보이는 별점 글자."""
        heading = re.search(r"<h2>리뷰(.*?)</h2>", self.page(f"/products/{product.slug}/"), re.S)
        return re.sub(r"<[^>]*>", "", heading.group(1)).strip()


class ProductListFeatureTest(ListTestCase):
    # 기능: 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products(self):
        for i in range(1, 6):
            make_product(f"판매 {i}", self.cake)
        make_product("중지 상품", self.cake, is_active=False)

        self.assertEqual(names(self.rows()), ["판매 1", "판매 2", "판매 3", "판매 4", "판매 5"])

    # 기능: 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_order_then_name(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("우유 식빵", bread)
        make_product("가나 식빵", bread)
        make_product("호두 롤", self.cake)
        make_product("녹차 롤", self.cake)

        expected = ["녹차 롤", "호두 롤", "가나 식빵", "우유 식빵"]
        self.assertEqual(names(self.rows()), expected)

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_three_ingredients_all_shown(self):
        make_product("세 가지", self.cake, ingredients=["호두", "버터", "달걀"])

        self.assertEqual(by_name(self.rows())["세 가지"]["ingredients"], "달걀, 버터, 호두")

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_four_ingredients_shortened(self):
        # 재료를 가나다 역순으로 만들어, 만든 순서대로 보이면 실패하게 한다.
        make_product("네 가지", self.cake, ingredients=["호두", "버터", "밀가루", "달걀"])

        self.assertEqual(by_name(self.rows())["네 가지"]["ingredients"], "달걀, 밀가루, 버터 외 1개")

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_zero_is_sold_out_and_one_is_shown(self):
        make_product("영업 0", self.cake, stocks=[(self.open1, 0)])
        make_product("영업 1", self.cake, stocks=[(self.open1, 1)])

        rows = by_name(self.rows())
        self.assertEqual(rows["영업 0"]["stock"], "품절")
        self.assertEqual(rows["영업 1"]["stock"], "1개")

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_sum_of_open_stores_only(self):
        # 리뷰를 함께 둬서, 재고와 리뷰를 한 번에 JOIN해 합이 부풀면 실패하게 한다.
        make_product("합산", self.cake, stocks=[(self.open1, 3), (self.open2, 4), (self.closed, 10)], reviews=[4, 5])
        make_product("휴업만", self.cake, stocks=[(self.closed, 5)])

        rows = by_name(self.rows())
        self.assertEqual(rows["합산"]["stock"], "7개")
        self.assertEqual(rows["휴업만"]["stock"], "품절")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_average_without_hidden_reviews(self):
        # 4, 4, 5, 4의 평균 4.25 → 4.3 (5 이상 올림)
        make_product("평균", self.cake, reviews=[4, 4, 5, 4, (1, True)])

        self.assertEqual(by_name(self.rows())["평균"]["rating"], "4.3 (4)")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_zero_and_one_review(self):
        make_product("없음", self.cake)
        make_product("숨김만", self.cake, reviews=[(1, True)])
        make_product("하나", self.cake, reviews=[5])

        rows = by_name(self.rows())
        self.assertEqual(rows["없음"]["rating"], "리뷰 없음")
        self.assertEqual(rows["숨김만"]["rating"], "리뷰 없음")
        self.assertEqual(rows["하나"]["rating"], "5.0 (1)")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_detail_shows_same_rating(self):
        rated = make_product("평균", self.cake, reviews=[4, 4, 5, 4, (1, True)])
        hidden_only = make_product("숨김만", self.cake, reviews=[(1, True)])

        self.assertEqual(self.detail_rating(rated), "4.3 (4)")
        self.assertEqual(self.detail_rating(hidden_only), "리뷰 없음")

    # 기능: 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        make_product("첫째", self.cake, slug="cake-001")
        make_product("둘째", self.cake, slug="cake-002")

        rows = by_name(self.rows())
        self.assertEqual(rows["첫째"]["href"], "/products/cake-001/")
        self.assertEqual(rows["둘째"]["href"], "/products/cake-002/")
        self.assertIn("둘째", self.page(rows["둘째"]["href"]))

    # 기능: 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_changes_appear_on_next_request(self):
        product = make_product("변경", self.cake, stocks=[(self.open1, 3), (self.open2, 4)], reviews=[4])
        row = self.rows()[0]
        self.assertEqual((row["stock"], row["rating"]), ("7개", "4.0 (1)"))

        Stock.objects.filter(product=product, store=self.open1).update(quantity=8)
        Review.objects.create(product=product, rating=5)
        row = self.rows()[0]
        self.assertEqual((row["stock"], row["rating"]), ("12개", "4.5 (2)"))

        Review.objects.filter(product=product, rating=5).update(is_hidden=True)
        self.assertEqual(self.rows()[0]["rating"], "4.0 (1)")

    # 기능: 종류를 고르면 그 종류의 판매 중인 상품만 보인다
    def test_r8_category_filter(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("호두 롤", self.cake)
        make_product("녹차 롤", self.cake)
        make_product("중지 롤", self.cake, is_active=False)
        make_product("우유 식빵", bread)

        self.assertEqual(names(self.rows("/products/?category=cake")), ["녹차 롤", "호두 롤"])

    # 기능: 각 줄에 그 상품의 종류와 정가가 보인다
    def test_r9_category_and_price_columns(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("호두 롤", self.cake, price=4350)
        make_product("우유 식빵", bread, price=5000)

        rows = by_name(self.rows())
        self.assertEqual((rows["호두 롤"]["category"], rows["호두 롤"]["price"]), ("케이크", "4,350원"))
        self.assertEqual((rows["우유 식빵"]["category"], rows["우유 식빵"]["price"]), ("식빵", "5,000원"))

    # 기능: 제목 옆에 목록에 보이는 상품 수가 보인다
    def test_r10_row_count(self):
        for i in range(5):
            make_product(f"판매 {i}", self.cake)
        make_product("중지 상품", self.cake, is_active=False)

        count = re.search(r'id="row-count">(.*?)<', self.page()).group(1)
        self.assertEqual(count, "5개")

    # 기능: 골드 회원에게만 회원가 칸이 보인다
    def test_r11_member_price_column_for_gold_only(self):
        make_product("호두 깜빠뉴", self.cake, price=4350)
        self.assertNotIn("member_price", self.rows()[0])

        self.client.post("/member/tier/", {"tier": "gold"})
        self.assertEqual(self.rows()[0]["member_price"], "3,910원")

    # 기능: 「리뷰 없음」은 흐린 글씨로 보인다
    def test_r12_no_review_is_muted(self):
        make_product("리뷰 있음", self.cake, reviews=[5])
        make_product("리뷰 없는 상품", self.cake)

        classes = re.findall(r'<td data-col="rating" class="([^"]*)">\s*([^<]*?)\s*</td>', self.page())
        muted = {text: "muted" in css.split() for css, text in classes}
        self.assertEqual(muted, {"5.0 (1)": False, "리뷰 없음": True})
