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

---

# 두 번째 리뷰 (code-review · `git diff baseline-2...fixed-2` · 커밋 `2791d1f`)

결과: **두 축 모두 필수 수정 없음.** 리뷰어는 읽기만 했고 검사 명령은 돌리지 않았다. 표준 문서(`CODING_STANDARDS.md` · `CONTRIBUTING.md`)와 이슈 트래커는 저장소에 없어 `CLAUDE.md`의 앱 코드 규칙과 smell baseline 12개를 썼다. 서브에이전트는 부르지 않고 두 축을 차례로 직접 했다(섞지 않았다).

## Standards

| 구분 | 위치 | 내용 | 확인 |
|---|---|---|---|
| 필수 수정 | 없음 | 바뀐 앱 파일은 CONTRACT-2 「수정 파일」 4개뿐. 테스트 값에 맞춘 분기 · 상수 없음. `unit_price`는 어떤 가격 · 할인율에도 같은 식. | 확인 |
| 참고 | `catalog/shop_views.py:7`, `catalog/context_processors.py:3` | possible Middle Man / 계층 어긋남. 계산과 할인율 읽기가 `templatetags/member.py`에 있고 뷰 · 컨텍스트 프로세서가 템플릿 태그 모듈에서 가져다 쓴다. 공용 모듈이 더 자연스럽지만, 수정 파일을 4개로 확정한 범위와 한 곳에 모으는 목적에는 맞다. | 확인 |
| 참고 | `catalog/templatetags/member.py:34-36` | possible Middle Man. `member_price` 필터가 `unit_price`를 그대로 넘긴다. 필터 등록에 필요한 얇은 래퍼라 합리적. | 확인 |
| 참고 | `catalog/shop_views.py:12-13` | possible Duplicated Code. `request.session.get("member_tier", "basic")`가 세 뷰에 반복. 이번 diff가 만든 것이 아니고 원래 코드. | 확인 |
| 참고 | `catalog/templatetags/member.py:25-28` | `rate == 0` 단락은 일반 등급 정가(P1)에 필요하다(없으면 4,355원이 4,350원으로 깎인다). 이유를 알려 주는 주석이 없다. | 확인 |

## Spec

| 구분 | 스펙 문장 | 결과 | 확인 |
|---|---|---|---|
| 필수 수정 | 없음 | 누락 · 범위 밖 동작 · 잘못 구현된 요구 없음. | 확인 |
| 충족 | P2 「목록 · 상세 · 장바구니 · 주문 모두 같은 값」 | 다섯 곳이 `unit_price` 하나를 거친다(목록 `product_list.html:22` · 상세 `shop_views.py:17` · 장바구니 `:63` · 주문 `:82`). | 확인 |
| 충족 | P3 줄 금액 = 표시 단가 × 수량 | `price * quantity`, 합계는 `sum`. 3,910 × 2 = 7,820원. | 코드 읽기 |
| 충족 | P4 · 제약 2 | 배너는 `{{ member_discount_rate }}`(`header_extra.html:11`). views · templates에 `0.9` · `10%` · `% 10` 없음(grep), `% 10`은 `member.py`에만. | 확인 |
| 충족 | 제약 1 · 3 | 설정을 읽는 곳은 `discount_rate` 하나. `bakery/settings.py:69` 그대로. | 확인 |
| 충족 | 제약 4 | 템플릿 변경은 배너 문구의 숫자 한 곳. `|won` 그대로, 할인율 10일 때 출력 문구 같음. | 확인 |
| 참고 | 설정에 없는 등급 | `.get(tier, 0)`이라 할인 없음(전에는 `KeyError`). 스펙에 없는 동작이지만 `TIERS`로 제한되어 실제 화면에서는 나오지 않는다. | 코드 확인 |
| 참고 | 할인율이 소수일 때(예: 12.5%) | 배너 문구 · `//` 계산이 어떻게 보일지 확인하지 못했다. 스펙은 정수 %만 다룬다. | 추측 |

요약: Standards 필수 0건 · 참고 4건(가장 큰 것은 뷰가 `templatetags` 모듈에서 계산 함수를 가져오는 계층 어긋남), Spec 필수 0건 · 참고 1건. 조치하지 않기로 한다(수정 파일 4개로 확정한 범위 안의 선택).
