# 기능 · 코드 · 테스트 매핑

- 규칙은 `CLAUDE.md` 「공통 규칙」 · 「이름 규칙」에 있다. ID 검사 테스트(`test_2_ids.py` · `test_3_ids.py`)가 이 파일의 「기능 매핑」 표를 읽는다.
- 테스트 칸의 이름은 그대로 `manage.py test <라벨>`에 붙여 쓴다. 여러 개는 `<br>`로 나눈다.
- 문제 1의 테스트 파일은 베이스라인 뒤라 주석에 ID를 넣지 않고 여기에만 적는다.
- `PRICING` 001~007은 요청 2의 검증 기준(P1~P4, C1, G1, G2)이다. 테스트 칸이 빈 행은 아직 테스트를 만들기 전인 기능이다.

## 공용 — 모든 화면이 실행하는 코드 (바뀌면 전부 돌린다)

| 파일 | 하는 일 |
|---|---|
| `templates/base.html` 「공용」 | 모든 화면의 틀 |
| `templates/partials/header_extra.html` 「공용」 | 머리글의 회원 등급 · 배너 · 장바구니 |
| `templates/partials/nav_extra.html` 「공용」 | 메뉴 |
| `catalog/context_processors.py` 「공용」 | 모든 화면에 회원 등급을 넘긴다 |
| `catalog/templatetags/member.py` 「공용」 | 회원가 · 할인율(머리글 배너가 모든 화면에서 불러온다) |
| `catalog/urls.py` 「공용」 | 머리글의 링크를 만든다 |
| `bakery/urls.py` 「공용」 | 주소 연결 |
| `bakery/settings.py` 「공용」 | 설정 |
| `catalog/models.py` 「공용」 | 여러 화면이 함께 쓰는 모델 |

## 기능 매핑

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | catalog/views.py:product_list<br>templates/catalog/product_list.html | T-CATALOG-001-FUNC-001 → catalog.tests.test_1_features.ProductListFeatureTest.test_r1_only_active_products | CONTRACT-1 R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | catalog/views.py:product_list<br>templates/catalog/product_list.html | T-CATALOG-002-FUNC-001 → catalog.tests.test_1_features.ProductListFeatureTest.test_r2_category_order_then_name | CONTRACT-1 R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | catalog/models.py:Product.ingredient_names 「공용」<br>catalog/views.py:product_list<br>templates/catalog/product_list.html | T-CATALOG-003-FUNC-001 → catalog.tests.test_1_features.ProductListFeatureTest.test_r3_three_ingredients_all_shown<br>T-CATALOG-003-FUNC-002 → catalog.tests.test_1_features.ProductListFeatureTest.test_r3_four_ingredients_shortened | CONTRACT-1 R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | catalog/models.py:Product.stock_total 「공용」<br>catalog/views.py:product_list<br>templates/catalog/product_list.html | T-CATALOG-004-FUNC-001 → catalog.tests.test_1_features.ProductListFeatureTest.test_r4_zero_is_sold_out_and_one_is_shown<br>T-CATALOG-004-FUNC-002 → catalog.tests.test_1_features.ProductListFeatureTest.test_r4_sum_of_open_stores_only | CONTRACT-1 R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | catalog/models.py:Product.rating_summary 「공용」<br>catalog/views.py:product_list<br>templates/catalog/product_list.html<br>catalog/shop_views.py:product_detail<br>templates/catalog/product_detail.html | T-CATALOG-005-FUNC-001 → catalog.tests.test_1_features.ProductListFeatureTest.test_r5_average_without_hidden_reviews<br>T-CATALOG-005-FUNC-002 → catalog.tests.test_1_features.ProductListFeatureTest.test_r5_zero_and_one_review<br>T-CATALOG-005-FUNC-003 → catalog.tests.test_1_features.ProductListFeatureTest.test_r5_detail_shows_same_rating | CONTRACT-1 R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | templates/catalog/product_list.html<br>catalog/urls.py 「공용」<br>catalog/shop_views.py:product_detail<br>templates/catalog/product_detail.html | T-CATALOG-006-FUNC-001 → catalog.tests.test_1_features.ProductListFeatureTest.test_r6_name_links_to_detail | CONTRACT-1 R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | catalog/views.py:product_list<br>catalog/models.py:Product.stock_total 「공용」<br>catalog/models.py:Product.rating_summary 「공용」<br>templates/catalog/product_list.html | T-CATALOG-007-FUNC-001 → catalog.tests.test_1_features.ProductListFeatureTest.test_r7_changes_appear_on_next_request | CONTRACT-1 R7 |
| F-CATALOG-008 | 종류를 고르면 그 종류의 판매 중인 상품만 보인다 | catalog/views.py:product_list<br>templates/catalog/product_list.html | T-CATALOG-008-FUNC-001 → catalog.tests.test_1_features.ProductListFeatureTest.test_r8_category_filter | CONTRACT-1 R8 |
| F-CATALOG-009 | 각 줄에 그 상품의 종류와 정가가 보인다 | catalog/views.py:product_list<br>templates/catalog/product_list.html<br>catalog/templatetags/bakery_format.py:won | T-CATALOG-009-FUNC-001 → catalog.tests.test_1_features.ProductListFeatureTest.test_r9_category_and_price_columns | CONTRACT-1 R9 |
| F-CATALOG-010 | 제목 옆에 목록에 보이는 상품 수가 보인다 | catalog/views.py:product_list<br>templates/catalog/product_list.html | T-CATALOG-010-FUNC-001 → catalog.tests.test_1_features.ProductListFeatureTest.test_r10_row_count | CONTRACT-1 R10 |
| F-PRICING-008 | 골드 회원에게만 회원가 칸이 보인다 | templates/catalog/product_list.html<br>catalog/templatetags/member.py:member_price 「공용」<br>catalog/templatetags/bakery_format.py:won<br>catalog/shop_views.py:set_tier<br>catalog/context_processors.py:member 「공용」<br>bakery/settings.py 「공용」 | T-PRICING-008-FUNC-001 → catalog.tests.test_1_features.ProductListFeatureTest.test_r11_member_price_column_for_gold_only | CONTRACT-1 R11 |
| F-CATALOG-011 | 「리뷰 없음」은 흐린 글씨로 보인다 | templates/catalog/product_list.html<br>catalog/models.py:Product.rating_summary 「공용」<br>catalog/views.py:product_list | T-CATALOG-011-FUNC-001 → catalog.tests.test_1_features.ProductListFeatureTest.test_r12_no_review_is_muted | CONTRACT-1 R12 |
| F-CATALOG-012 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | catalog/views.py:product_list<br>catalog/models.py:Product.ingredient_names 「공용」<br>catalog/models.py:Product.stock_total 「공용」<br>catalog/models.py:Product.rating_summary 「공용」<br>templates/catalog/product_list.html | T-CATALOG-012-REG-001 → catalog.tests.test_1_problem.ProductListQueryCountTest.test_g1_query_count_does_not_grow | CONTRACT-1 G1 |
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | catalog/templatetags/member.py:member_price 「공용」<br>catalog/shop_views.py:product_detail<br>catalog/shop_views.py:cart_view<br>catalog/shop_views.py:order_create<br>catalog/views.py:product_list<br>templates/catalog/product_list.html<br>templates/partials/header_extra.html 「공용」 | T-PRICING-001-FUNC-001 → catalog.tests.test_2_features.MemberPriceFeatureTest.test_p1_basic_tier_sees_list_price | CONTRACT-2 P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | catalog/templatetags/member.py:member_price 「공용」<br>catalog/shop_views.py:product_detail<br>catalog/shop_views.py:cart_view<br>catalog/shop_views.py:order_create<br>bakery/settings.py 「공용」 | T-PRICING-002-FUNC-001 → catalog.tests.test_2_features.MemberPriceFeatureTest.test_p2_gold_member_price | CONTRACT-2 P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | catalog/templatetags/member.py:member_price 「공용」<br>catalog/shop_views.py:cart_view<br>catalog/shop_views.py:order_create<br>templates/catalog/cart.html<br>templates/catalog/order_complete.html | T-PRICING-003-FUNC-001 → catalog.tests.test_2_features.MemberPriceFeatureTest.test_p3_line_amounts_and_total | CONTRACT-2 P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | templates/partials/header_extra.html 「공용」<br>catalog/templatetags/member.py:discount_rate 「공용」<br>bakery/settings.py 「공용」 | T-PRICING-004-FUNC-001 → catalog.tests.test_2_features.MemberPriceFeatureTest.test_p4_banner_shows_applied_rate | CONTRACT-2 P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | catalog/templatetags/member.py:member_price 「공용」<br>catalog/shop_views.py:product_detail<br>catalog/shop_views.py:cart_view<br>catalog/shop_views.py:order_create | T-PRICING-005-REG-001 → catalog.tests.test_2_problem.MemberPriceProblemTest.test_c1_cart_matches_detail | CONTRACT-2 C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | catalog/templatetags/member.py:member_price 「공용」<br>catalog/templatetags/member.py:discount_rate 「공용」<br>catalog/shop_views.py:product_detail<br>catalog/shop_views.py:cart_view<br>catalog/shop_views.py:order_create<br>templates/partials/header_extra.html 「공용」 | T-PRICING-006-REG-001 → catalog.tests.test_2_problem.MemberPriceProblemTest.test_g1_screens_follow_setting | CONTRACT-2 G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | catalog/templatetags/member.py:discount_rate 「공용」<br>catalog/templatetags/member.py:member_price 「공용」<br>catalog/shop_views.py:product_detail<br>catalog/shop_views.py:cart_view<br>catalog/shop_views.py:order_create<br>templates/partials/header_extra.html 「공용」 | T-PRICING-007-REG-001 → catalog.tests.test_2_problem.MemberPriceProblemTest.test_g2_rate_has_single_source | CONTRACT-2 G2 |
| F-PRICING-009 | 주문하면 화면의 금액이 저장되고 장바구니가 비워진다 | catalog/shop_views.py:order_create<br>catalog/shop_views.py:order_complete<br>catalog/models.py:Order 「공용」<br>templates/catalog/order_complete.html | T-PRICING-009-FUNC-001 → catalog.tests.test_2_features.MemberPriceFeatureTest.test_p5_order_is_saved_and_cart_emptied | CONTRACT-2 P5 |
| F-COMMON-001 | 상품 상세에 재료 · 영업 매장 재고 · 리뷰가 보인다 | catalog/shop_views.py:product_detail<br>templates/catalog/product_detail.html | T-COMMON-001-FUNC-001 → catalog.tests.test_2_features.MemberPriceFeatureTest.test_p6_detail_shows_ingredients_stock_reviews | CONTRACT-2 P6 |
| F-COMMON-002 | 모든 화면이 머리글의 회원 등급 선택과 함께 열린다 | templates/base.html 「공용」<br>templates/partials/header_extra.html 「공용」<br>catalog/templatetags/member.py:discount_rate 「공용」<br>catalog/shop_views.py:set_tier<br>catalog/views.py:home<br>catalog/views.py:product_list<br>reservations/views.py:reservation_new | T-COMMON-002-FUNC-001 → catalog.tests.test_2_features.MemberPriceFeatureTest.test_p7_every_screen_opens_with_tier_select | CONTRACT-2 P7 |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | reservations/views.py:reservation_new<br>templates/reservations/done.html | T-PICKUP-001-FUNC-001 → reservations.tests.test_3_features.PickupKeepFeatureTest.test_ok_reservation_saved_with_notification | CONTRACT-3 OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | reservations/views.py:reservation_new | T-PICKUP-002-FUNC-001 → reservations.tests.test_3_features.PickupKeepFeatureTest.test_rp2_business_hours | CONTRACT-3 RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | reservations/views.py:reservation_new | T-PICKUP-003-FUNC-001 → reservations.tests.test_3_features.PickupKeepFeatureTest.test_rp3_lead_time | CONTRACT-3 RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | reservations/views.py:reservation_new | T-PICKUP-004-FUNC-001 → reservations.tests.test_3_features.PickupKeepFeatureTest.test_rp4_max_days | CONTRACT-3 RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | reservations/views.py:reservation_new | T-PICKUP-005-FUNC-001 → reservations.tests.test_3_features.PickupKeepFeatureTest.test_rp5_quantity_range | CONTRACT-3 RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | reservations/views.py:reservation_new | T-PICKUP-006-FUNC-001 → reservations.tests.test_3_features.PickupKeepFeatureTest.test_rp6_daily_limit_same_time | CONTRACT-3 RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | reservations/views.py:reservation_new<br>templates/reservations/new.html | T-PICKUP-007-FUNC-001 → reservations.tests.test_3_features.PickupKeepFeatureTest.test_prio_first_rule_message_only | CONTRACT-3 PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | reservations/views.py:reservation_new | T-PICKUP-008-REG-001 → reservations.tests.test_3_problem.PickupProblemTest.test_c1_closed_weekday | CONTRACT-3 C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | reservations/views.py:reservation_new | T-PICKUP-009-REG-001 → reservations.tests.test_3_problem.PickupProblemTest.test_c2_daily_limit_across_times | CONTRACT-3 C2 |
| F-PICKUP-010 | 예약 현황 표는 날짜 · 매장 · 상품별 예약 합계와 한도 초과를 보여 준다 | reservations/status.py:daily_status<br>reservations/views.py:reservation_new<br>templates/reservations/_status.html<br>templates/reservations/new.html<br>templates/reservations/done.html | T-PICKUP-010-FUNC-001 → reservations.tests.test_3_features.PickupKeepFeatureTest.test_stat_daily_status_table | CONTRACT-3 STAT |
