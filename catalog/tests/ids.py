"""기능 · 테스트 ID 검사의 공통 로직.

`notes/FEATURE_MAP.md`의 매핑 표(기능 ID | 기능 | 코드 | 테스트(ID → 이름) | 검증 기준 번호)와
테스트 파일의 주석(`# 기능: … · F-… · T-…`)이 CLAUDE.md 「이름 규칙」의 ID 규칙과 맞는지 본다.

- 형식: 기능 ID `F-{DOMAIN}-{NNN}` · 테스트 ID `T-{DOMAIN}-{NNN}-{TYPE}-{NNN}`
- 중복: 같은 기능 ID · 같은 테스트 ID가 두 번 나오면 안 된다.
- 어긋남: 매핑이 말하는 테스트 이름과 테스트 주석의 ID가 서로 다르면 안 된다.
- 테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 건너뛴다.

문제마다 보는 테스트 파일 묶음(strict)이 다르다. strict 묶음 안의 테스트는 주석에 ID가 반드시 있어야 하고,
그 밖의 테스트(예: 문제 1의 베이스라인 뒤에는 고치지 않는 테스트)는 주석에 ID가 있을 때만 맞는지 본다.
"""

import re
from dataclasses import dataclass, field
from pathlib import Path

from django.conf import settings

DOMAINS = ("CATALOG", "PRICING", "PICKUP", "COMMON")
TYPES = ("FUNC", "REG", "INT", "PERF")

FEATURE_ID = re.compile(r"F-(?:%s)-\d{3}" % "|".join(DOMAINS))
TEST_ID = re.compile(r"T-(?:%s)-\d{3}-(?:%s)-\d{3}" % ("|".join(DOMAINS), "|".join(TYPES)))
# 주석 안에서 ID처럼 생긴 글자를 찾는 느슨한 모양(형식이 틀린 ID도 잡으려고)
FEATURE_LIKE = re.compile(r"\bF-[A-Za-z]+-\d+\b")
TEST_LIKE = re.compile(r"\bT-[A-Za-z]+-\d+-[A-Za-z]+-\d+\b")
MAPPED_TEST = re.compile(r"^(T-\S+)\s*→\s*(\w+)$")
DEF_TEST = re.compile(r"^\s*def (test_\w+)\(")

EMPTY_CELLS = ("", "-", "—")


def base_dir():
    return Path(settings.BASE_DIR)


def map_path():
    return base_dir() / "notes" / "FEATURE_MAP.md"


@dataclass
class Row:
    fid: str
    name: str
    code: str
    tests_cell: str
    criteria: str
    tests: list = field(default_factory=list)  # [(테스트 ID, 테스트 이름)]
    bad_tests: list = field(default_factory=list)  # 「ID → 이름」 꼴이 아닌 조각


def parse_map(text):
    """매핑 문서에서 기능 행(첫 칸이 `F-`로 시작하는 표의 줄)을 읽는다. (행 목록, 문제 목록)을 돌려준다."""
    rows, problems = [], []
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not cells or not cells[0].startswith("F-"):
            continue
        if len(cells) != 5:
            problems.append(f"{cells[0]}: 열이 {len(cells)}개다(기능 ID | 기능 | 코드 | 테스트 | 검증 기준 번호 = 5개여야 한다)")
            continue
        row = Row(*cells)
        if row.tests_cell not in EMPTY_CELLS:
            for piece in re.split(r"<br\s*/?>", row.tests_cell):
                piece = piece.strip()
                if not piece:
                    continue
                found = MAPPED_TEST.match(piece)
                if found:
                    row.tests.append((found.group(1), found.group(2)))
                else:
                    row.bad_tests.append(piece)
        rows.append(row)
    return rows, problems


def format_problems(rows):
    """ID 형식과 중복을 본다. 테스트 칸이 빈 행도 기능 ID는 본다."""
    problems = []
    seen_features, seen_tests = {}, {}
    for row in rows:
        if not FEATURE_ID.fullmatch(row.fid):
            problems.append(f"{row.fid}: 기능 ID 형식이 F-{{DOMAIN}}-{{NNN}}이 아니다(DOMAIN은 {' · '.join(DOMAINS)})")
        if row.fid in seen_features:
            problems.append(f"{row.fid}: 기능 ID가 두 번 나온다")
        seen_features[row.fid] = True
        for piece in row.bad_tests:
            problems.append(f"{row.fid}: 테스트 칸의 「{piece}」가 「T-… → 테스트 이름」 꼴이 아니다")
        for tid, name in row.tests:
            if not TEST_ID.fullmatch(tid):
                problems.append(f"{tid}: 테스트 ID 형식이 T-{{DOMAIN}}-{{NNN}}-{{TYPE}}-{{NNN}}이 아니다(TYPE은 {' · '.join(TYPES)})")
                continue
            # 앞쪽 DOMAIN-NNN은 그 기능의 것과 같아야 한다
            if tid[2:].rsplit("-", 2)[0] != row.fid[2:]:
                problems.append(f"{tid}: 기능 {row.fid}의 테스트인데 ID의 기능 부분이 다르다")
            if tid in seen_tests:
                problems.append(f"{tid}: 테스트 ID가 두 번 나온다({seen_tests[tid]} · {row.fid})")
            seen_tests[tid] = row.fid
    return problems


def collect_tests(paths):
    """테스트 파일에서 `def test_…`와 그 바로 위 주석 한 줄을 모은다. {이름: [(파일, 주석)]}"""
    found = {}
    for path in paths:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
        for i, line in enumerate(lines):
            match = DEF_TEST.match(line)
            if not match:
                continue
            j = i - 1
            while j >= 0 and lines[j].strip().startswith("@"):  # 데코레이터는 건너뛴다
                j -= 1
            comment = lines[j].strip() if j >= 0 and lines[j].strip().startswith("#") else ""
            found.setdefault(match.group(1), []).append((Path(path), comment))
    return found


def comment_problems(rows, found, strict_paths):
    """매핑과 테스트 주석이 어긋나는 곳을 찾는다. 테스트 칸이 빈 행은 건너뛴다."""
    strict_paths = {Path(p) for p in strict_paths}
    problems = []
    mapped = {}  # 테스트 ID → (기능 ID, 테스트 이름)
    features = {row.fid for row in rows}
    for row in rows:
        for tid, name in row.tests:
            mapped[tid] = (row.fid, name)
            if name not in found:
                problems.append(f"{tid}: 매핑이 말하는 테스트 {name}가 테스트 파일에 없다")
                continue
            in_scope = [comment for path, comment in found[name] if path in strict_paths]
            if in_scope and not any(row.fid in c and tid in c for c in in_scope):
                problems.append(f"{tid}: {name} 바로 위 주석 끝에 {row.fid} · {tid}가 없다(주석: 「{in_scope[0]}」)")
    for name, items in found.items():
        for path, comment in items:
            for tid in TEST_LIKE.findall(comment):
                if tid not in mapped:
                    problems.append(f"{path.name}:{name}: 주석의 {tid}가 매핑에 없다")
                elif mapped[tid][1] != name:
                    problems.append(f"{path.name}:{name}: 주석의 {tid}는 매핑에서 {mapped[tid][1]}의 ID다")
            for fid in FEATURE_LIKE.findall(comment):
                if fid not in features:
                    problems.append(f"{path.name}:{name}: 주석의 {fid}가 매핑에 없다")
    return problems


class FeatureIdChecks:
    """문제마다 서브클래스가 `strict_globs`(주석에 ID가 반드시 있어야 하는 테스트 파일 묶음)를 정한다.

    `django.test.SimpleTestCase`와 함께 상속한다. 예) `class T(FeatureIdChecks, SimpleTestCase)`.
    """

    strict_globs = ()  # 예: (("catalog/tests", "test_2_*.py"),)

    def _rows(self):
        text = map_path().read_text(encoding="utf-8")
        rows, problems = parse_map(text)
        self.assertFalse(problems, "매핑 표의 줄 모양: " + " / ".join(problems))
        return rows

    def _all_test_files(self):
        files = []
        for app in ("catalog", "reservations"):
            files += sorted((base_dir() / app / "tests").glob("test_*.py"))
        # ID 검사 테스트 자신은 건너뛴다(예시 문장이 들어 있다)
        return [p for p in files if not p.stem.endswith("_ids")]

    def _strict_files(self):
        files = []
        for folder, pattern in self.strict_globs:
            files += sorted((base_dir() / folder).glob(pattern))
        return [p for p in files if not p.stem.endswith("_ids")]

    def test_id_formats_and_duplicates(self):
        # ID 형식 · 중복
        problems = format_problems(self._rows())
        self.assertFalse(problems, "ID 형식 · 중복: " + " / ".join(problems))

    def test_id_mapping_matches_test_comments(self):
        # 매핑과 테스트 주석의 어긋남
        rows = self._rows()
        found = collect_tests(self._all_test_files())
        problems = comment_problems(rows, found, self._strict_files())
        self.assertFalse(problems, "매핑과 테스트 주석이 어긋난다: " + " / ".join(problems))
