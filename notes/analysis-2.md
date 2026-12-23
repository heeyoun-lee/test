# 문제 2 회원가 — 원인 분석 (2단계, 코드는 고치지 않았다)

## 1. 요청이 지나가는 길

| 화면 | 주소 → 함수 | 금액을 만드는 곳 | 10% 계산 | 4,350원 → |
|---|---|---|---|---|
| 목록 | `/products/` → `views.product_list` | `product_list.html:22` → `templatetags/member.py:16-18` | 설정값, 10원 미만 버림 | 3,910원 |
| 상세 | `/products/<slug>/` → `shop_views.product_detail` | `shop_views.py:17-19` | 설정값, 10원 미만 버림 | 3,910원 |
| 장바구니 | `/cart/` → `shop_views.cart_view` | `shop_views.py:68-72` | `0.9`, 10원 단위 반올림 | **3,920원** |
| 주문 | `POST /order/` → `shop_views.order_create` | `shop_views.py:91-94` | `0.9`, 버림 | 3,910원 |
| 주문 완료 | `/order/<id>/` → `shop_views.order_complete` | 저장된 값(`order_complete.html:12-19`) | 계산 없음 | 3,910원 |
| 헤더 배너 | 모든 화면 `base.html:57` | `partials/header_extra.html:11` | 「10%」 글자 | — |

## 2. 원인 — 계산이 네 곳에 따로 있고 장바구니만 반올림이다

- 상세: 4350 × (100 − 10) // 100 = 3915 → 3915 − 3915 % 10 = **3910**
- 장바구니(`shop_views.py:70`): 4350 × 0.9 = 3915.0 → `Decimal(3915.0).quantize(Decimal("1E1"), ROUND_HALF_UP)`는 391.5십원을 392십원으로 올려 **3920**
- 2개: 장바구니 3920 × 2 = 7,840원, 주문 int(3915.0) // 10 * 10 = 3910 → 7,820원
- 잰 값(장바구니 단가 3,920 · 상세 3,910 · 합계 7,840 · 주문 7,820)과 모두 맞는다.
- seed의 일반 상품 정가는 50원 단위다(`catalog/seeding.py:92`). 끝이 50원인 정가는 장바구니 단가가 10원 비싸고, 100원 단위 정가는 차이가 없다.
- 15%로 덮어쓰면 목록 · 상세만 3,690원이 되고 장바구니 3,920원, 주문 3,910원, 배너 「10%」는 그대로다(측정 2/5).

## 3. 할인율을 15%로 바꿀 때 지금 고쳐야 하는 곳 — 4곳

| 번호 | 파일:줄 | 고칠 것 |
|---|---|---|
| 1 | `bakery/settings.py:69` | 설정값(원래 고치는 곳, 운영팀 몫) |
| 2 | `catalog/shop_views.py:70` | 장바구니의 `0.9` |
| 3 | `catalog/shop_views.py:92` | 주문의 `0.9` |
| 4 | `templates/partials/header_extra.html:11` | 배너의 「10%」 |

- 동작에는 영향이 없지만 낡는 주석: `shop_views.py:69`, `:92`
- 고칠 필요 없는 곳: `shop_views.py:17`, `templatetags/member.py:16`(설정을 읽는다)
- 고친 뒤 예상: 1곳(설정)

## 4. 고칠 방법 두 가지

| 항목 | 방법 A(추천): `member.py`를 한 곳으로 | 방법 B: 새 `catalog/pricing.py` |
|---|---|---|
| 내용 | `discount_rate(tier)`를 더하고 `member_price`가 쓴다. 상세 · 장바구니 · 주문은 `member_price` 호출, 배너는 `{% load member %}` + `member_tier\|discount_rate` | 계산을 새 모듈로 옮기고 뷰 · 필터 · 컨텍스트 프로세서가 부른다. 배너는 컨텍스트 값 |
| 바꾸는 파일 | `templatetags/member.py` · `shop_views.py` · `header_extra.html` (3개) | `pricing.py` · `shop_views.py` · `templatetags/member.py` · `context_processors.py` · `header_extra.html` (5개) |
| 예상 결과 | 설정 반영 5/5, 설정 참조 1, 하드코딩 0, 바꿀 곳 1 | 같음 |
| 장단점 | 파일이 적다. 대신 업무 계산이 템플릿 태그 모듈에 있고 뷰가 그것을 import한다 | 구조가 깔끔하다. 대신 「공용」 `context_processors.py`까지 바뀐다 |

**추천: A.** 바꾸는 파일이 적고 화면 글자가 그대로다.

틀리기 쉬운 곳:
- 지금 `member_price` 식은 할인율 0에서도 일의 자리를 버린다. 장바구니 · 주문이 일반 등급에도 부르게 되므로 할인율이 0이면 정가를 그대로 돌려줘야 한다(P1).
- 설정 참조는 1곳이어야 하므로 `shop_views.py`의 `settings` 읽기를 없앤다(G2). 안 쓰게 되는 `Decimal` import도 뺀다.
- `.py` docstring에 `10%` · `0.9`를 적으면 하드코딩으로 센다.

## 5. 범위

- 수정 파일: `catalog/templatetags/member.py` · `catalog/shop_views.py` · `templates/partials/header_extra.html`
- 건드리지 않을 파일: `bakery/settings.py` · `catalog/context_processors.py` · `catalog/views.py` · `catalog/models.py` · `templatetags/bakery_format.py` · `templates/base.html` · `templates/catalog/` · `reservations/`
- 함께 영향받는 화면: 머리글을 쓰는 모든 화면(홈 · 목록 · 상세 · 장바구니 · 주문 완료 · 픽업 예약 · 예약 완료), 목록의 회원가 칸
- 주문 완료는 저장된 값을 보여 주므로 코드는 바꾸지 않는다. 과거 주문 금액도 바꿀 것이 없다(주문은 버림으로 저장됐다).

## 6. 영향을 받는 기능

| 기능 | 화면 | 규칙 |
|---|---|---|
| 일반 등급은 정가, 배너 없음 | 모든 금액 화면 | P1 |
| 골드 회원가 = 버림 값 | 목록 · 상세 · 장바구니 · 주문 | P2 · C1 |
| 줄 금액 · 합계 | 장바구니 · 주문 | P3 · C1 |
| 배너 할인율 | 모든 화면 | P4 |
| 주문하면 금액이 저장되고 장바구니가 비워진다 | 주문 | 새 기능 |
| 상세의 재료 · 영업 매장 재고 · 리뷰 | 상세 | 새 기능 |
| 머리글과 함께 모든 화면이 열린다 | 전체 | 새 기능 |
| 골드 회원에게만 회원가 칸 | 목록 | 요청 1의 F-PRICING-008 |

## 7. 확인하지 못한 것 (추측)

- 고친 뒤의 수치는 예상이다. 반올림 계산은 코드로 계산했고 1단계 측정값과 일치한다.
- 검증 도구의 `APP_CODE` 목록(`harness/problems/p2_member_price.py`)에 `catalog/pricing.py`가 있어, 교안은 방법 B를 염두에 둔 것일 수 있다.
