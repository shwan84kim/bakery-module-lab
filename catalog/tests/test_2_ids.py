"""문제 2 ID 검사: 기능 · 테스트 ID가 규칙대로 붙어 있고 매핑과 테스트 주석이 어긋나지 않는지 본다.

공통 로직은 `catalog/tests/ids.py`. 이 파일은 문제 2의 테스트 파일(`test_2_*.py`)을 strict로 본다:
그 안의 테스트는 매핑에 올라 있으면 주석 끝에 기능 ID · 테스트 ID가 반드시 있어야 한다.
테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 건너뛴다.
"""

from pathlib import Path

from django.test import SimpleTestCase

from catalog.tests import ids
from catalog.tests.ids import FeatureIdChecks


class Problem2IdTest(FeatureIdChecks, SimpleTestCase):
    strict_globs = (("catalog/tests", "test_2_*.py"),)


MAP_OK = """
| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | templates/partials/header_extra.html (공용) | T-PRICING-004-FUNC-001 → test_p4_banner | P4 |
| F-PRICING-005 | 아직 테스트가 없는 기능 | catalog/shop_views.py:order_create | | O1 |
"""


class IdCheckerDetectsMistakesTest(SimpleTestCase):
    """ID 검사기 자체가 어긋남을 실제로 잡는지 작은 문서로 확인한다."""

    def rows(self, text):
        rows, problems = ids.parse_map(text)
        self.assertEqual(problems, [])
        return rows

    def test_ok_map_has_no_problems_and_empty_test_cell_is_skipped(self):
        rows = self.rows(MAP_OK)
        self.assertEqual(len(rows), 2)
        self.assertEqual(ids.format_problems(rows), [])
        found = {"test_p4_banner": [(Path("t.py"), "# 기능: 배너 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001")]}
        self.assertEqual(ids.comment_problems(rows, found, [Path("t.py")]), [])

    def test_bad_format_is_reported(self):
        rows = self.rows(MAP_OK.replace("F-PRICING-004", "F-PRICING-4").replace("T-PRICING-004-FUNC-001", "T-PRICING-004-UNIT-001"))
        problems = ids.format_problems(rows)
        self.assertTrue(any("기능 ID 형식" in p for p in problems), problems)
        self.assertTrue(any("테스트 ID 형식" in p for p in problems), problems)

    def test_unknown_domain_is_reported(self):
        rows = self.rows(MAP_OK.replace("F-PRICING-005", "F-SHOP-005"))
        self.assertTrue(any("기능 ID 형식" in p for p in ids.format_problems(rows)))

    def test_duplicate_ids_are_reported(self):
        rows = self.rows(MAP_OK.replace("F-PRICING-005", "F-PRICING-004"))
        self.assertTrue(any("기능 ID가 두 번" in p for p in ids.format_problems(rows)))
        twice = MAP_OK + "| F-PRICING-006 | 다른 기능 | x.py | T-PRICING-004-FUNC-001 → test_other | P5 |\n"
        problems = ids.format_problems(self.rows(twice))
        self.assertTrue(any("테스트 ID가 두 번" in p for p in problems), problems)
        self.assertTrue(any("기능 부분이 다르다" in p for p in problems), problems)

    def test_comment_that_disagrees_with_map_is_reported(self):
        rows = self.rows(MAP_OK)
        wrong = {"test_p4_banner": [(Path("t.py"), "# 기능: 배너 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-002")]}
        problems = ids.comment_problems(rows, wrong, [Path("t.py")])
        self.assertTrue(problems, "주석의 테스트 ID가 매핑과 다른데 잡지 못했다")
        missing = {"test_p4_banner": [(Path("t.py"), "# 기능: 배너 (P4)")]}
        self.assertTrue(ids.comment_problems(rows, missing, [Path("t.py")]), "strict 파일의 주석에 ID가 없는데 잡지 못했다")
        self.assertEqual(ids.comment_problems(rows, missing, []), [], "strict가 아닌 파일은 ID가 없어도 건너뛴다")

    def test_mapped_test_missing_from_files_is_reported(self):
        rows = self.rows(MAP_OK)
        self.assertTrue(any("테스트 파일에 없다" in p for p in ids.comment_problems(rows, {}, [])))

    def test_comment_with_id_not_in_map_is_reported(self):
        rows = self.rows(MAP_OK)
        stray = {"test_x": [(Path("t.py"), "# 기능: 없는 기능 · F-PRICING-099 · T-PRICING-099-FUNC-001")]}
        problems = ids.comment_problems(rows, stray, [])
        self.assertEqual(sum("매핑에 없다" in p for p in problems), 2, problems)
