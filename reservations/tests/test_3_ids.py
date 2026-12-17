"""문제 3 ID 검사: 기능 · 테스트 ID가 규칙대로 붙어 있고 매핑과 테스트 주석이 어긋나지 않는지 본다.

공통 로직은 `catalog/tests/ids.py`. 이 파일은 문제 3의 테스트 파일(`test_3_*.py`)을 strict로 본다:
그 안의 테스트는 매핑에 올라 있으면 주석 끝에 기능 ID · 테스트 ID가 반드시 있어야 한다.
테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 건너뛴다.
"""

from django.test import SimpleTestCase

from catalog.tests.ids import FeatureIdChecks


class Problem3IdTest(FeatureIdChecks, SimpleTestCase):
    strict_globs = (("reservations/tests", "test_3_*.py"),)
