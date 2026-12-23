"""기능 ID · 테스트 ID 검사의 공통 로직. 규칙은 CLAUDE.md 「이름 규칙」, 대상은 notes/FEATURE_MAP.md와 테스트 주석."""

import ast
import re
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[2]
MAP_FILE = APP_DIR / "notes" / "FEATURE_MAP.md"
MAP_HEADING = "## 기능 매핑"
APPS = ("catalog", "reservations")
# 문제 1의 테스트는 ID 규칙보다 먼저 베이스라인이 되어 주석에 ID가 없어도 된다(매핑에만 적는다).
PROBLEMS_WITHOUT_COMMENT_IDS = {1}

DOMAIN = "(CATALOG|PRICING|PICKUP|COMMON)"
FEATURE_ID = re.compile(rf"F-{DOMAIN}-(?!000)\d{{3}}")
TEST_ID = re.compile(rf"T-{DOMAIN}-(?!000)\d{{3}}-(FUNC|REG|INT|PERF)-(?!000)\d{{3}}")
ANY_ID = re.compile(r"\b[FT]-[A-Z]+-\d[\w-]*")
TEST_FILE = re.compile(r"test_(\d+)_(features|problem)")


def read_map(errors):
    """[(기능 ID, [(테스트 ID, 테스트 라벨)])] — 「기능 매핑」 표의 행."""
    text = MAP_FILE.read_text(encoding="utf-8")
    if MAP_HEADING not in text:
        errors.append(f"매핑에 「{MAP_HEADING}」 절이 없다")
        return []
    section = text.split(MAP_HEADING, 1)[1].split("\n## ", 1)[0]
    table = [line.strip() for line in section.splitlines() if line.strip().startswith("|")]
    rows = []
    for line in table[2:]:  # 머리글과 구분선은 뺀다
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) != 5:
            errors.append(f"매핑 행의 칸 수가 5가 아니다: {line[:60]}")
            continue
        tests = []
        for entry in filter(None, (part.strip() for part in cells[3].split("<br>"))):
            test_id, arrow, label = entry.partition("→")
            if not arrow:
                errors.append(f"{cells[0]}: 테스트 칸이 「ID → 이름」 꼴이 아니다: {entry}")
                continue
            tests.append((test_id.strip(), label.strip()))
        rows.append((cells[0], tests))
    return rows


def check_map(rows, errors):
    """매핑 안의 형식 · 중복. 테스트 칸이 빈 행도 기능 ID는 확인한다."""
    seen = set()
    for feature, tests in rows:
        if not FEATURE_ID.fullmatch(feature):
            errors.append(f"기능 ID 형식이 아니다: {feature}")
        if feature in seen:
            errors.append(f"기능 ID가 겹친다: {feature}")
        seen.add(feature)
        for test_id, label in tests:
            if not TEST_ID.fullmatch(test_id):
                errors.append(f"테스트 ID 형식이 아니다: {test_id}")
            elif not test_id.startswith(f"T{feature[1:]}-"):
                errors.append(f"테스트 ID의 영역 · 번호가 기능과 다르다: {feature} / {test_id}")
            if test_id in seen:
                errors.append(f"테스트 ID가 겹친다: {test_id}")
            seen.add(test_id)
            if label.split(".")[0] not in APPS:
                errors.append(f"{test_id}: 테스트 이름이 앱 이름으로 시작하지 않는다: {label}")


def read_tests(app):
    """{테스트 라벨: (문제 번호, 바로 위 주석 한 줄)} — 그 앱의 test_N_features · test_N_problem."""
    found = {}
    for path in sorted((APP_DIR / app / "tests").glob("test_*.py")):
        match = TEST_FILE.fullmatch(path.stem)
        if not match:
            continue
        source = path.read_text(encoding="utf-8")
        lines = source.splitlines()
        for cls in (node for node in ast.parse(source).body if isinstance(node, ast.ClassDef)):
            for func in cls.body:
                if not isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)) or not func.name.startswith("test_"):
                    continue
                first_line = min([func.lineno, *(d.lineno for d in func.decorator_list)])
                above = lines[first_line - 2].strip()
                comment = above if above.startswith("#") else ""
                found[f"{app}.tests.{path.stem}.{cls.name}.{func.name}"] = (int(match.group(1)), comment)
    return found


def check(app):
    """어긋난 곳의 설명 목록. 비어 있으면 통과."""
    errors = []
    rows = read_map(errors)
    check_map(rows, errors)
    tests = read_tests(app)

    by_label = {}
    for feature, entries in rows:  # 테스트 칸이 빈 행은 여기서 저절로 건너뛴다
        for test_id, label in entries:
            if label.split(".")[0] != app:
                continue
            by_label.setdefault(label, []).append((feature, test_id))
            if label not in tests:
                errors.append(f"{test_id}: 매핑의 테스트가 파일에 없다: {label}")

    for label, (problem, comment) in tests.items():
        ids = ANY_ID.findall(comment)
        if not ids:
            if problem not in PROBLEMS_WITHOUT_COMMENT_IDS:
                errors.append(f"주석에 ID가 없다: {label}")
            elif label not in by_label:
                errors.append(f"매핑에 없는 테스트다: {label}")
            continue
        features = [i for i in ids if i.startswith("F-")]
        test_ids = [i for i in ids if i.startswith("T-")]
        if len(features) != 1 or len(test_ids) != 1:
            errors.append(f"주석에는 기능 ID와 테스트 ID가 하나씩 있어야 한다: {label}")
            continue
        if (features[0], test_ids[0]) not in by_label.get(label, []):
            errors.append(f"주석과 매핑이 다르다: {label} — 주석 {features[0]} · {test_ids[0]}")
    return errors
