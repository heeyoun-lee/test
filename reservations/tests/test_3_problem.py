"""문제 3 재현 테스트 — 휴무 요일 판단(C1)과 하루 한도 합산(C2). 고치기 전에는 실패가 정상이다.

지금 = 2026-12-01(화) 14:00.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"
MSG_CLOSED = "선택한 날(월요일)은 본점 휴무일입니다."
MSG_OVER = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class PickupProblemTest(TestCase):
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

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday(self):
        for date, time, message in [("2026-12-07", "11:00", MSG_CLOSED), ("2026-12-06", "11:00", None),
                                    ("2026-12-07", "07:59", MSG_CLOSED)]:
            with self.subTest(date=date, time=time), frozen_now(NOW):
                # Given 본점 월요일 휴무 (setUp)
                # When 월요일 · 일요일에 2개 예약 / Then 월요일은 휴무 안내(영업시간 안내보다 먼저), 일요일은 접수
                self.check_reserve(2, date, time, message)

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_across_times(self):
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)
        rows = [
            ("2026-12-02", "11:00", "2026-12-02", 3, MSG_OVER),
            ("2026-12-03", "11:00", "2026-12-03", 2, None),
            ("2026-12-04", "08:00", "2026-12-04", 3, MSG_OVER),  # 08:00 서울은 UTC로 전날이다
            ("2026-12-08", "11:00", "2026-12-05", 10, None),  # 다른 날의 예약은 세지 않는다
        ]
        for prior_date, prior_time, date, quantity, message in rows:
            with self.subTest(prior=f"{prior_date} {prior_time}", quantity=quantity), frozen_now(NOW):
                # Given 먼저 예약한 10개
                self.check_reserve(10, prior_date, prior_time)
                # When 12:00에 더 예약 / Then 그날 합계가 한도를 넘으면 남은 수량 안내
                self.check_reserve(quantity, date, "12:00", message)
