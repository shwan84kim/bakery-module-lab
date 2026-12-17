# 문제 3 수정 리뷰 (review-diff · 비교 기준 fixed-2 · 커밋 전 변경 포함)

결과: **필수 수정 없음.** 앱 파일은 리뷰어가 고치지 않았다. 비교 기준은 `baseline-3`이 아니라 `fixed-2`다(문제 2를 고친 커밋 위에서 고쳤고, `baseline-3`과 비교하면 문제 2의 파일이 함께 나온다).

## 확인한 결과

| 확인 | 결과 | 근거 |
|---|---|---|
| 1. 범위 | 통과 | `git status --short`는 ` M reservations/views.py` 한 줄, `git diff fixed-2 --name-only`도 이 파일 하나다. 승인한 「수정 파일」과 같다. 테스트 · harness · seed · `docs/`는 그대로다. 판단 순서 · 안내 문구 · 저장 코드 · 숫자 설정도 diff에 없다. |
| 2. 기능 유지 | 통과 | `[회귀 테스트] 11개 중 11개 통과` · ★ 9개 중 9개 · `[재현 테스트] 2개 중 2개 통과` · `test_3_ids.py` 2개 중 2개 통과 · 테스트 없는 기능 0개. `check.py all`은 `[완료 확인] 공통 테스트 통과`. |
| 3. 요청 완료 | 통과 | 휴무 판단 `reservations/views.py:51`이 `pickup_date.weekday() == setting.closed_weekday`(월 = 0, RP1의 번호와 같다). 하루 한도는 `views.py:65-72`의 하루 구간 합계. C1 · C2 통과. 금지된 방법(결과 저장 · 페이지 나누기)은 없다. |

### 특히 확인한 두 가지
- **서울 시각 하루 경계(00:00 · 23:59): 그대로다.** `day_start` = 그날 00:00, `day_end` = 다음 날 00:00(`views.py:65-66`), 둘 다 `make_aware`로 서울 시각이다(`TIME_ZONE="Asia/Seoul"`, `USE_TZ=True`). 필터는 `pickup_at__gte=day_start, pickup_at__lt=day_end`라서 00:00 · 23:59는 세고 전날 23:59 · 다음 날 00:00은 세지 않는다. UTC로는 전날인 08:00 예약도 서울 날짜 기준으로 센다. DAY · C2 테스트가 이 경계를 확인했다.
- **매장 · 상품 조건: 그대로다.** 필터에 `store=store, product=product`가 남아 있고(`views.py:68`) 한도 조회(`views.py:63`)도 그대로다. SCOPE 테스트 통과.

## 지적

| 구분 | 파일:줄 | 내용 | 조치 |
|---|---|---|---|
| 필수 수정 | 없음 | | |
| 참고 | `notes/FEATURE_MAP.md` | 매핑이 고치기 전 줄 번호를 가리켰다(합계 65-68 · 한도 62-70 등). 오류는 아니고 정리 문제다(ID 검사는 통과). | **반영함**: 줄 번호를 수정 뒤 값으로 고쳤다(OK 76-88 · NOSAVE 76-79 · 한도 62-74 · 합계 65-72 · 우선순위 마지막 73). |
| 참고 | `reservations/views.py:65-66` | 하루 구간을 `make_aware(combine(...))`로 만든다. 서울은 서머타임이 없어 문제없고, `views.py:42`의 `pickup_at`과 같은 방식이라 일관된다. 날짜가 7일 이내로 제한되어 `date.max` 오버플로 위험도 없다. | 조치 필요 없음. |
| 참고 | 검증 범위 | 리뷰어는 `--label after`가 파일을 쓰므로 돌리지 않았다. `[범위]`는 `git diff fixed-2 --name-only`로 확인했다. | 메인 대화가 `check.py 3 --label after --base fixed-2`로 `[범위] 통과`를 확인했다(보고 참조). |

테스트 데이터에 맞춘 분기나 상수 없음. 문제와 관련 없는 코드 변경 없음.
