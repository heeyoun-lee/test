"""문제 3 회귀 테스트 — 지킬 기능(notes/keep-3.md). 고치기 전후 모두 통과해야 한다.

지금 = 2026-12-01(화) 14:00. 휴무 요일 판단에 걸리지 않게 픽업 날짜는 화~토요일로 잡는다.
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"
MSG_TIME = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_DATE = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_QUANTITY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_OVER = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class PickupKeepFeatureTest(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category(), slug=SLUG)

    def check_reserve(self, quantity, date, time, message=None):
        """화면에 예약을 보내 결과를 확인한다. message가 없으면 접수(1건씩 저장), 있으면 그 안내와 저장 0건."""
        before = saved_counts()
        result = reserve(self.client, self.store, SLUG, quantity, date, time)
        saved = {key: count - before[key] for key, count in saved_counts().items()}
        if message is None:
            self.assertTrue(result["ok"], result["message"])
            self.assertEqual(saved, {"reservations": 1, "notifications": 1})
        else:
            self.assertEqual(result["message"], message)
            self.assertEqual(saved, {"reservations": 0, "notifications": 0})

    def status_rows(self, response):
        """「예약 현황」 표에서 (픽업 날짜, 합계, 한도, 상태) 글자를 읽는다."""
        table = re.search(r'id="reservation-status">(.*?)</table>', response.content.decode("utf-8"), flags=re.S).group(1)
        rows = []
        for row in re.findall(r"<tr>(.*?)</tr>", table, flags=re.S):
            cells = {col: re.sub(r"<[^>]+>", "", text).strip() for col, text in re.findall(r'data-col="(\w+)">(.*?)</td>', row, flags=re.S)}
            if cells:
                rows.append((cells["date"], cells["total"], cells["limit"], cells["state"]))
        return rows

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_reservation_saved_with_notification(self):
        for date, time, quantity in [("2026-12-02", "11:00", 2)]:
            with self.subTest(date=date, time=time, quantity=quantity), frozen_now(NOW):
                # Given 본점 · 호두 깜빠뉴 (setUp)
                # When 수요일 11:00에 2개 예약 / Then 「예약 완료」 · 예약 1건 · 알림 1건
                self.check_reserve(quantity, date, time)

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_business_hours(self):
        for time, message in [("19:30", None), ("19:31", MSG_TIME), ("08:00", None), ("07:59", MSG_TIME)]:
            with self.subTest(time=time), frozen_now(NOW):
                # Given 본점 08:00~20:00 (setUp)
                # When 수요일 그 시각에 2개 예약 / Then 접수 또는 영업시간 안내
                self.check_reserve(2, "2026-12-02", time, message)

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_lead_time(self):
        for time, message in [("16:00", None), ("15:59", MSG_LEAD)]:
            with self.subTest(time=time), frozen_now(NOW):
                # Given 지금 14:00
                # When 오늘 그 시각에 2개 예약 / Then 접수 또는 2시간 안내
                self.check_reserve(2, "2026-12-01", time, message)

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_max_days(self):
        for date, message in [("2026-12-08", None), ("2026-12-09", MSG_DATE)]:
            with self.subTest(date=date), frozen_now(NOW):
                # Given 오늘 12-01
                # When 7일째 · 8일째 11:00에 2개 예약 / Then 접수 또는 날짜 안내
                self.check_reserve(2, date, "11:00", message)

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_range(self):
        for quantity, message in [(1, None), (10, None), (0, MSG_QUANTITY), (11, MSG_QUANTITY)]:
            with self.subTest(quantity=quantity), frozen_now(NOW):
                # Given 하루 한도는 기본 20개
                # When 수요일 11:00에 그 수량 예약 / Then 접수 또는 수량 안내
                self.check_reserve(quantity, "2026-12-02", "11:00", message)

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_daily_limit_same_time(self):
        for date, quantity, message in [("2026-12-02", 2, None), ("2026-12-03", 3, MSG_OVER)]:
            with self.subTest(quantity=quantity), frozen_now(NOW):
                # Given 한도 12개, 같은 날 11:00에 10개
                DailyCapacity.objects.get_or_create(store=self.store, product=self.product, daily_limit=12)
                self.check_reserve(10, date, "11:00")
                # When 같은 시각에 더 예약 / Then 접수 또는 남은 수량 안내
                self.check_reserve(quantity, date, "11:00", message)

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_first_rule_message_only(self):
        for quantity, date, time, message in [(11, "2026-12-09", "07:59", MSG_QUANTITY)]:
            with self.subTest(quantity=quantity, date=date, time=time), frozen_now(NOW):
                # Given 수량 · 날짜 · 영업시간을 함께 어기는 입력
                # When 예약 / Then 수량 안내 하나만, 저장 없음
                self.check_reserve(quantity, date, time, message)

    # 기능: 예약 현황 표는 날짜 · 매장 · 상품별 예약 합계와 한도 초과를 보여 준다 (STAT) · F-PICKUP-010 · T-PICKUP-010-FUNC-001
    def test_stat_daily_status_table(self):
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)
        for saved, added, total, state in [(10, 2, "12개", "정상"), (13, 0, "13개", "한도 초과")]:
            with self.subTest(total=total), frozen_now(NOW):
                # Given 12-02 11:00에 이미 저장된 예약
                Reservation.objects.all().delete()
                Reservation.objects.create(store=self.store, product=self.product, quantity=saved,
                                           pickup_at=at("2026-12-02 11:00"), created_at=at(NOW))
                # When 2개를 더 예약하거나(예약 완료 화면), 예약 화면을 연다
                if added:
                    response = self.client.post("/reservations/new/", {"store": self.store.pk, "product": SLUG, "quantity": added,
                                                                       "pickup_date": "2026-12-02", "pickup_time": "11:00"})
                    self.assertContains(response, "예약 완료")
                else:
                    response = self.client.get("/reservations/new/")
                # Then 표의 합계 · 한도 · 상태
                self.assertEqual(self.status_rows(response), [("12-02(수)", total, "12개", state)])
