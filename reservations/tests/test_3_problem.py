"""문제 3 재현 테스트: 고치기 전에는 실패하는 것이 맞고, 고친 뒤 통과해야 한다.

C1 휴무 요일에는 거절하고 휴무가 아닌 요일에는 받는다 / C2 하루 한도는 시각이 달라도 그날 합계로 센다.
기대값은 업무 규칙(docs/rules-3.md RP1 · RP6, 결정 테이블 E2 · E3 · E8 · E9)으로 계산한 값이다.
지금 화면의 결과(월요일 예약 완료 · 한도를 넘긴 예약 완료)를 정답으로 옮기지 않았다.
공통 조건: 본점 08:00~20:00, 월요일 휴무, 호두 깜빠뉴(본점 하루 한도 12개), 지금 = 2026-12-01(화) 14:00 서울 시각
(PickupBase.setUp이 frozen_now로 고정한다).
"""

from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import make_pickup_store, reserve, saved_counts
from reservations.tests.test_3_features import DONE, OTHER_SLUG, SLUG, PickupBase, existing, over

CLOSED_MON = "선택한 날(월요일)은 본점 휴무일입니다."


class ClosedWeekdayProblemTest(PickupBase):
    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-012 · T-PICKUP-012-REG-001
    def test_c1_monday_rejected_sunday_accepted(self):
        rows = [("2026-12-07", CLOSED_MON, 0), ("2026-12-06", DONE, 1)]  # E2 월요일 · E3 일요일 — (날짜, 안내, 저장된 예약 수)
        for date, expected, saved in rows:
            with self.subTest(date=date):
                # When
                result = reserve(self.client, self.store, SLUG, 2, date, "11:00")
                # Then
                self.assertShown(result, expected)
                self.assertEqual(saved_counts(), {"reservations": saved, "notifications": saved})

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-012 · T-PICKUP-012-REG-002
    def test_c1_other_stores_closed_weekdays(self):
        # Given: 일요일 · 수요일 · 금요일이 휴무인 매장(앞뒤 요일을 가려내려고 요일 번호가 다른 매장을 쓴다)
        stores = {name: make_pickup_store(name, opens=8, closes=20, closed_weekday=day)
                  for name, day in (("수원점", 6), ("강남점", 2), ("송파점", 4))}
        rows = [  # (매장, 날짜, 시각, 보여야 할 안내)
            ("수원점", "2026-12-06", "11:00", "선택한 날(일요일)은 수원점 휴무일입니다."),
            ("수원점", "2026-12-05", "11:00", DONE),  # 토요일
            ("수원점", "2026-12-07", "11:00", DONE),  # 월요일
            ("강남점", "2026-12-02", "11:00", "선택한 날(수요일)은 강남점 휴무일입니다."),
            ("강남점", "2026-12-01", "16:00", DONE),  # 화요일
            ("강남점", "2026-12-03", "11:00", DONE),  # 목요일
            ("송파점", "2026-12-04", "11:00", "선택한 날(금요일)은 송파점 휴무일입니다."),
        ]
        for name, date, time, expected in rows:
            with self.subTest(store=name, date=date):
                # When
                result = reserve(self.client, stores[name], SLUG, 2, date, time)
                # Then
                self.assertShown(result, expected)

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-012 · T-PICKUP-012-REG-003
    def test_c1_closed_message_comes_before_hours_and_limit(self):
        rows = [([], 2, "19:45"),  # 영업시간 밖이기도 하다
                ([(10, "2026-12-07 11:00")], 3, "11:00")]  # 한도를 넘기도 한다
        for earlier, quantity, time in rows:
            with self.subTest(time=time, quantity=quantity):
                # Given
                Reservation.objects.all().delete()
                for count, when in earlier:
                    existing(self.store, self.product, count, when)
                # When
                result = reserve(self.client, self.store, SLUG, quantity, "2026-12-07", time)
                # Then
                self.assertShown(result, CLOSED_MON)
                self.assertEqual(saved_counts()["notifications"], 0)


class DailyLimitProblemTest(PickupBase):
    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-013 · T-PICKUP-013-REG-001
    def test_c2_limit_counts_the_whole_day(self):
        d = "2026-12-02"
        # (상품, 먼저 있던 예약 [(일시, 수량)], 이어서 넣는 예약 [(시각, 수량, 보여야 할 안내)])
        rows = [
            (SLUG, [(f"{d} 11:00", 10)], [("12:00", 3, over(2)), ("12:00", 2, DONE), ("13:00", 1, over(0))]),  # E8 · E9
            (SLUG, [(f"{d} 12:00", 10)], [("11:00", 3, over(2)), ("11:00", 2, DONE)]),  # 앞선 시각도 센다
            (SLUG, [(f"{d} 09:00", 5), (f"{d} 11:00", 5)], [("12:00", 3, over(2)), ("12:00", 2, DONE)]),  # 여러 건
            (OTHER_SLUG, [(f"{d} 11:00", 10), (f"{d} 13:00", 8)], [("12:00", 3, over(2)), ("12:00", 2, DONE)]),  # 한도 행 없음(20)
            (SLUG, [(f"{d} 00:00", 10)], [("12:00", 3, over(2))]),  # 서울 시각 하루의 첫 시각
            (SLUG, [(f"{d} 23:59", 10)], [("12:00", 3, over(2))]),  # 서울 시각 하루의 마지막 시각
            (SLUG, [("2026-12-01 23:59", 5), (f"{d} 11:00", 10), ("2026-12-03 00:00", 5)],
             [("12:00", 2, DONE), ("13:00", 1, over(0))]),  # 전날 · 다음 날은 세지 않는다
        ]
        for slug, earlier, bookings in rows:
            with self.subTest(slug=slug, earlier=earlier):
                # Given
                Reservation.objects.all().delete()
                product = self.product if slug == SLUG else self.other_product
                for when, quantity in earlier:
                    existing(self.store, product, quantity, when)
                for time, quantity, expected in bookings:
                    # When
                    result = reserve(self.client, self.store, slug, quantity, d, time)
                    # Then
                    self.assertShown(result, expected)

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-013 · T-PICKUP-013-REG-002
    def test_c2_other_store_same_day_not_counted(self):
        # Given: 수원점 한도 12, 같은 날 11:00에 10개
        other_store = make_pickup_store("수원점", opens=8, closes=20, closed_weekday=0)
        DailyCapacity.objects.create(store=other_store, product=self.product, daily_limit=12)
        existing(other_store, self.product, 10, "2026-12-02 11:00")
        # When
        result = reserve(self.client, self.store, SLUG, 10, "2026-12-02", "12:00")
        # Then
        self.assertShown(result, DONE)  # 본점은 그날 0개
