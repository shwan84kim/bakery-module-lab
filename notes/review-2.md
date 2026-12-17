# 문제 2 수정 리뷰 (review-diff · 베이스라인 baseline-2 · 커밋 전 변경 포함)

결과: **필수 수정 없음.** 앱 파일은 리뷰어가 고치지 않았다. `git diff baseline-2` · `git status` · `check.py 2 --label after` 출력으로 확인했다.

## 확인한 결과

### 1. 범위 — 통과
- 수정된 파일 4개는 `harness/CONTRACT-2.md:39`의 「수정 파일」과 같다: `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html`.
- `[범위] 통과 — baseline-2 뒤 수정 파일 4개 중 4개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로`
- `bakery/settings.py`는 그대로다: `MEMBER_DISCOUNT_RATES = {"basic": 0, "gold": 10}`(`bakery/settings.py:69`, 제약 3).
- 테스트 · seed · `harness/` · `bakery/diagnostics.py`는 diff에 없다.

### 2. 기능 유지 — 통과
- `[회귀 테스트] 5개 중 5개 통과`(P1 · P2 · P3 · P4 · O1).
- `[영향 범위] … 영향을 받는 기능 8개 · 그중 테스트가 없는 기능 0개`
- `test_2_ids.py` 9개 중 9개 통과.

### 3. 요청 완료 — 통과
- `[재현 테스트] 3개 중 3개 통과`: C1 장바구니 단가 3,910원 · 상세 3,910원 / G1 설정 반영 화면 5/5 / G2 설정 참조 1곳 · 하드코딩 0곳.
- 전후: 장바구니 단가 3,920 → 3,910원, 합계 7,840 → 7,820원, 15%로 바꿀 곳 4 → 1.
- 제약 1: 설정은 `catalog/templatetags/member.py:18`의 `discount_rate` 한 곳에서만 읽는다.
- 제약 2: 뷰 · 템플릿에 `0.9` · `10%`가 없다. 배너는 `{{ member_discount_rate }}`, 10원 버림은 `member.py`의 `unit_price`에만 있다.
- 제약 4: 표시 형식 · 화면 구성 그대로(템플릿 변경은 배너 숫자 한 줄).
- 테스트 데이터에 맞춘 분기나 상수 없음. 원인과 무관한 변경 없음.

## 지적

| 구분 | 파일:줄 | 내용 | 조치 |
|---|---|---|---|
| 필수 수정 | 없음 | 없음 | 없음 |
| 참고 | `catalog/templatetags/member.py:27-28` | `rate == 0`이면 정가 그대로, 설정에 없는 등급은 `.get(tier, 0)`으로 할인 없음. 예전 `member_price` 필터와 상세 뷰는 설정에 없는 등급이면 `KeyError`였다. 동작이 너그러워졌지만 요청 범위 안이다. | 필요 없음. 등급이 늘면 `TIERS`(`catalog/shop_views.py:9`)와 설정을 함께 고친다. |
| 참고 | `check.py`의 `[알림]` | before · after 측정이 모두 커밋 전(dirty) 상태. 비교는 유효하다고 나왔다. | 커밋한 뒤 `check.py 2 --label after`만 다시 돌리면 기록이 깔끔하다. before는 다시 재지 않는다. |
| 참고 | 검사 출력 `[측정]` | Git Bash 콘솔 인코딩으로 한글이 `?`로 깨졌다. 숫자 · 통과 여부는 영향 없음. | PowerShell에서 실행하면 정상일 가능성이 크다(추측). |

직접 확인하지 못한 것: 화면에서 15%로 바꿔 본 실제 동작(G1 `설정 반영 화면 5/5` 출력만 근거).
