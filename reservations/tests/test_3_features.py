"""문제 3 회귀 테스트: 픽업 예약 화면이 고치기 전후에 같은 결과를 내는지 확인한다.

기대값은 업무 규칙(docs/rules-3.md)과 결정 테이블(E1~E9)로 계산한 값이다. 지금 화면 값을 베끼지 않았다.
데이터는 notes/keep-3.md 「정답 데이터셋」(입력 → 정답)대로 만든다. 한 줄 = subTest 한 행이다.
공통 조건: 본점 08:00~20:00, 월요일 휴무, 호두 깜빠뉴(본점 하루 한도 12개) · 버터 식빵(한도 행 없음 = 20개),
지금 = 2026-12-01(화) 14:00 서울 시각 — setUp이 frozen_now로 고정하므로 모든 테스트가 이 시각 아래서 돈다.
월요일 · 일요일 · 시각이 다른 같은 날 합산은 이번에 고칠 재현 테스트(test_3_problem.py)가 맡는다.
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Notification, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"
OTHER_SLUG = "butter-loaf"
DONE = re.compile(r"^예약 완료: 확인 번호 P\d{5}$")

MSG_QTY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_RANGE = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."


def over(left):
    return f"선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 {left}개)."


def existing(store, product, quantity, when):
    """먼저 있던 예약 한 건을 저장한다(Given). 제공 도구에는 예약을 미리 넣는 함수가 없다."""
    return Reservation.objects.create(store=store, product=product, quantity=quantity, pickup_at=at(when), created_at=at(NOW))


class PickupBase(TestCase):
    def setUp(self):
        clock = frozen_now(NOW)  # 지금 시각 고정: 모든 테스트가 2026-12-01(화) 14:00 서울 시각으로 돈다
        clock.__enter__()
        self.addCleanup(clock.__exit__, None, None, None)
        cat = make_category("빵", "bread", 1)
        self.product = make_product("호두 깜빠뉴", cat, slug=SLUG)
        self.other_product = make_product("버터 식빵", cat, slug=OTHER_SLUG)
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)

    def assertShown(self, result, expected):
        """DONE이면 「예약 완료: 확인 번호 P…」, 아니면 안내 문구가 글자 그대로여야 한다."""
        if expected is DONE:
            self.assertRegex(result["message"], DONE, f"기대 「예약 완료: 확인 번호 …」, 실제 「{result['message']}」")
        else:
            self.assertEqual(result["message"], expected)


class SaveFeaturesTest(PickupBase):
    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_accepted_saves_one_reservation_and_one_notification(self):
        rows = [("2026-12-02", "11:00", 2, 1), ("2026-12-03", "09:00", 1, 2)]  # (날짜, 시각, 수량, 저장된 수) — E1, 이어서 한 건 더
        for date, time, quantity, saved in rows:
            with self.subTest(date=date, time=time, quantity=quantity):
                # When
                result = reserve(self.client, self.store, SLUG, quantity, date, time)
                # Then
                self.assertShown(result, DONE)
                self.assertEqual(saved_counts(), {"reservations": saved, "notifications": saved})
                booked = Reservation.objects.latest("id")
                self.assertEqual((booked.quantity, booked.pickup_at), (quantity, at(f"{date} {time}")))
                note = Notification.objects.latest("id").message
                for part in ("본점", f"{date[5:7]}/{date[8:]} {time}", "호두 깜빠뉴", f"{quantity}개", booked.confirmation_code):
                    self.assertIn(part, note)

    # 기능: 거절하면 아무것도 저장하지 않는다 (NOSAVE) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_nosave_rejections_store_nothing(self):
        rows = [(11, "2026-12-02", "11:00", MSG_QTY), (2, "2026-12-09", "11:00", MSG_RANGE),
                (2, "2026-12-02", "19:45", MSG_HOURS), (2, "2026-12-01", "15:30", MSG_LEAD)]
        for quantity, date, time, message in rows:
            with self.subTest(date=date, time=time, quantity=quantity):
                # When
                result = reserve(self.client, self.store, SLUG, quantity, date, time)
                # Then
                self.assertShown(result, message)
                self.assertEqual(saved_counts(), {"reservations": 0, "notifications": 0})

    # 기능: 거절하면 아무것도 저장하지 않는다 (NOSAVE) · F-PICKUP-002 · T-PICKUP-002-FUNC-002
    def test_nosave_over_limit_keeps_only_the_earlier_reservation(self):
        # Given
        existing(self.store, self.product, 10, "2026-12-02 11:00")
        # When
        result = reserve(self.client, self.store, SLUG, 3, "2026-12-02", "11:00")
        # Then
        self.assertShown(result, over(2))
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 0})


class WeekdayFeaturesTest(PickupBase):
    # 기능: 휴무가 아닌 요일(화~토)은 받는다 (RP1) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp1_tuesday_to_saturday_accepted(self):
        rows = [("2026-12-01", "16:00"), ("2026-12-02", "11:00"), ("2026-12-03", "11:00"),
                ("2026-12-04", "11:00"), ("2026-12-05", "11:00")]  # 화 수 목 금 토
        for date, time in rows:
            with self.subTest(date=date):
                # When
                result = reserve(self.client, self.store, SLUG, 2, date, time)
                # Then
                self.assertShown(result, DONE)
        self.assertEqual(saved_counts(), {"reservations": 5, "notifications": 5})


class HoursFeaturesTest(PickupBase):
    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp2_boundaries(self):
        rows = [("19:30", DONE), ("19:31", MSG_HOURS), ("19:45", MSG_HOURS), ("08:00", DONE), ("07:59", MSG_HOURS)]
        for time, expected in rows:
            with self.subTest(time=time):
                # When
                result = reserve(self.client, self.store, SLUG, 1, "2026-12-03", time)
                # Then
                self.assertShown(result, expected)

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-004 · T-PICKUP-004-FUNC-002
    def test_rp2_message_uses_the_store_hours(self):
        # Given: 09:00~21:00 매장
        other = make_pickup_store("수원점", opens=9, closes=21, closed_weekday=0)
        msg = "픽업 시각은 09:00~20:30 사이여야 합니다."
        for time, expected in [("20:30", DONE), ("20:31", msg), ("08:59", msg)]:
            with self.subTest(time=time):
                # When
                result = reserve(self.client, other, SLUG, 1, "2026-12-03", time)
                # Then
                self.assertShown(result, expected)

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp3_two_hours_boundary(self):
        rows = [("16:00", DONE), ("15:59", MSG_LEAD), ("15:30", MSG_LEAD)]  # 16:00은 정확히 2시간 뒤
        for time, expected in rows:
            with self.subTest(time=time):
                # When
                result = reserve(self.client, self.store, SLUG, 1, "2026-12-01", time)
                # Then
                self.assertShown(result, expected)

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp4_seven_day_boundary(self):
        rows = [("2026-12-08", "11:00", DONE), ("2026-12-09", "11:00", MSG_RANGE), ("2026-12-10", "11:00", MSG_RANGE),
                ("2026-12-01", "17:00", DONE), ("2026-11-30", "11:00", MSG_RANGE)]  # 12-08 = 7일째, 11-30 = 어제
        for date, time, expected in rows:
            with self.subTest(date=date):
                # When
                result = reserve(self.client, self.store, SLUG, 1, date, time)
                # Then
                self.assertShown(result, expected)


class QuantityFeaturesTest(PickupBase):
    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_rp5_quantity_boundaries(self):
        rows = [(1, DONE), (10, DONE), (0, MSG_QTY), (11, MSG_QTY)]  # 받는 값은 합계 11 ≤ 12라 한도에 걸리지 않는다
        for quantity, expected in rows:
            with self.subTest(quantity=quantity):
                # When
                result = reserve(self.client, self.store, SLUG, quantity, "2026-12-03", "11:00")
                # Then
                self.assertShown(result, expected)


class LimitFeaturesTest(PickupBase):
    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-008 · T-PICKUP-008-FUNC-001
    def test_rp6_same_time_over_limit_rejected_exact_fill_accepted(self):
        # Given: 한도 12, 11:00에 10개
        existing(self.store, self.product, 10, "2026-12-02 11:00")
        rows = [(3, over(2)), (2, DONE), (1, over(0))]  # 10+3=13 거절 · 10+2=12 딱 채움 · 12+1=13 남은 0개
        for quantity, expected in rows:
            with self.subTest(quantity=quantity):
                # When
                result = reserve(self.client, self.store, SLUG, quantity, "2026-12-02", "11:00")
                # Then
                self.assertShown(result, expected)

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-008 · T-PICKUP-008-FUNC-002
    def test_rp6_default_limit_20_without_capacity_row(self):
        # Given: 한도 행이 없는 상품(기본 20), 11:00에 10개
        existing(self.store, self.other_product, 10, "2026-12-02 11:00")
        for quantity, expected in [(10, DONE), (1, over(0))]:  # 10+10=20 받음 · 20+1=21 거절
            with self.subTest(quantity=quantity):
                # When
                result = reserve(self.client, self.store, OTHER_SLUG, quantity, "2026-12-02", "11:00")
                # Then
                self.assertShown(result, expected)

    # 기능: 한도는 같은 매장 · 같은 상품의 예약만 센다 (SCOPE) · F-PICKUP-009 · T-PICKUP-009-FUNC-001
    def test_scope_other_product_and_other_store_not_counted(self):
        # Given: 같은 시각에 다른 상품 10개 + 다른 매장 10개
        other_store = make_pickup_store("수원점", opens=8, closes=20, closed_weekday=0)
        existing(self.store, self.other_product, 10, "2026-12-02 11:00")
        existing(other_store, self.product, 10, "2026-12-02 11:00")
        # When
        result = reserve(self.client, self.store, SLUG, 10, "2026-12-02", "11:00")
        # Then
        self.assertShown(result, DONE)

    # 기능: 한도는 같은 매장 · 같은 상품의 예약만 센다 (SCOPE) · F-PICKUP-009 · T-PICKUP-009-FUNC-002
    def test_scope_capacity_row_of_other_store_not_used(self):
        # Given: 수원점 한도 5, 본점 한도 12
        other_store = make_pickup_store("수원점", opens=8, closes=20, closed_weekday=0)
        DailyCapacity.objects.create(store=other_store, product=self.product, daily_limit=5)
        rows = [(self.store, 10, DONE), (other_store, 6, over(5))]
        for store, quantity, expected in rows:
            with self.subTest(store=store.name):
                # When
                result = reserve(self.client, store, SLUG, quantity, "2026-12-02", "11:00")
                # Then
                self.assertShown(result, expected)

    # 기능: 다른 날의 예약은 세지 않는다 (DAY) · F-PICKUP-010 · T-PICKUP-010-FUNC-001
    def test_day_other_days_not_counted(self):
        rows = [[(10, "2026-12-03 11:00")],  # E9와 같은 모양, 다른 날
                [(10, "2026-12-01 23:59"), (10, "2026-12-03 00:00")]]  # 서울 시각 하루의 앞뒤 경계 바로 밖
        for earlier in rows:
            with self.subTest(earlier=earlier):
                # Given
                Reservation.objects.all().delete()
                for quantity, when in earlier:
                    existing(self.store, self.product, quantity, when)
                # When
                result = reserve(self.client, self.store, SLUG, 10, "2026-12-02", "12:00")
                # Then
                self.assertShown(result, DONE)  # 그날 합계는 0 + 10 ≤ 12


class PriorityFeaturesTest(PickupBase):
    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-011 · T-PICKUP-011-FUNC-001
    def test_prio_highest_priority_message_only(self):
        # (먼저 있던 예약, 수량, 날짜, 시각, 보여야 할 안내)
        rows = [
            ([], 11, "2026-12-09", "19:45", MSG_QTY),  # 수량 > 날짜
            ([], 11, "2026-12-07", "11:00", MSG_QTY),  # 수량 > 휴무
            ([], 2, "2026-12-09", "19:45", MSG_RANGE),  # 날짜 > 영업시간
            ([], 2, "2026-12-14", "11:00", MSG_RANGE),  # 날짜 > 휴무(7일 밖의 월요일)
            ([], 2, "2026-11-30", "11:00", MSG_RANGE),  # 날짜 > 휴무(어제인 월요일)
            ([], 2, "2026-12-01", "07:00", MSG_HOURS),  # 영업시간 > 2시간
            ([(10, "2026-12-02 19:45")], 3, "2026-12-02", "19:45", MSG_HOURS),  # 영업시간 > 한도
            ([(10, "2026-12-01 15:30")], 3, "2026-12-01", "15:30", MSG_LEAD),  # 2시간 > 한도
        ]
        for earlier, quantity, date, time, expected in rows:
            with self.subTest(date=date, time=time, quantity=quantity):
                # Given
                Reservation.objects.all().delete()
                for count, when in earlier:
                    existing(self.store, self.product, count, when)
                # When
                result = reserve(self.client, self.store, SLUG, quantity, date, time)
                # Then
                self.assertShown(result, expected)
