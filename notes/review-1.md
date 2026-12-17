# 문제 1 코드 리뷰 (review-diff, 베이스라인 baseline-1)

결론: 필수 수정 없음. 범위 · 기능 유지 · 요청 완료 세 가지 확인 모두 통과.

| 확인 | 결과 | 근거 |
|---|---|---|
| 범위 | 통과 | `[범위] 통과 — baseline-1 뒤 수정 파일 3개 중 3개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로` (`catalog/models.py` · `catalog/views.py` · `templates/catalog/product_list.html`) |
| 기능 유지 | 통과 | `[회귀 테스트] 10개 중 10개 통과` · `[화면] 표 해시 4곳 중 4곳 같음` |
| 요청 완료 | 통과 | `[재현 테스트] 1개 중 1개 통과` (G1: 쿼리 수 케이크 6 · 식빵·하드빵 6 · 전체 5개). 쿼리 수 103 → 6, 603 → 6, 3,002 → 5, 행 수는 그대로. 제약 1 · 2를 어기지 않음(페이지 나누기 · 캐시 없음, 요청마다 `Prefetch`로 새로 조회) |

diff에서 본 것
- 테스트 데이터 값에 맞춘 분기나 상수는 없다.
- `ingredient_names` · `stock_total` · `rating_summary`는 미리 가져온 값이 있을 때만 그것을 쓰고, 없으면 기존 조회로 돌아간다. 상품 상세(`product_detail.html:21`)는 동작이 그대로다.
- 재료 `order_by("name")` · 재고 `store__is_open=True` · 리뷰 `is_hidden=False` 조건을 그대로 옮겼다.

## 필수 수정

없음

## 참고

| 파일:줄 | 내용 | 고칠 방법 |
|---|---|---|
| `catalog/models.py` (`hasattr(self, "prefetched_…")` 분기 3곳) | 뷰가 `to_attr` 이름을 어기거나 빠뜨리면 오류 없이 기존 조회로 돌아가 쿼리 수가 다시 늘 수 있다. 지금은 G1이 잡는다. | 고칠 필요 없음. 이름을 건드릴 때는 G1을 돌린다. |
| `harness/check.py` 출력 | before · after 모두 커밋하지 않은 상태(`*-dirty`)에서 쟀다. 비교는 유효하다. | 커밋한 뒤 after만 다시 재면 기록이 깔끔하다(참여자가 한다). |

## 추측

- 터미널 인코딩 때문에 `[측정]` 줄의 한글이 깨져 보였다. 값에는 영향이 없다고 본다.
- 리뷰 시점에는 `check.py all`과 `manage.py test` 전체를 돌리지 않았다(`check.py all`은 수정 스킬이 따로 돌려 통과).
