import json
from pathlib import Path

from eval_lab.models import Check, TestCase


def load_cases(path: Path) -> list[TestCase]:
    cases: list[TestCase] = []
    seen: set[str] = set()
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            checks = [Check(**item) for item in row["checks"]]
            case = TestCase(
                id=row["id"],
                prompt=row["prompt"],
                capability=row["capability"],
                language=row.get("language", "en"),
                reference=row.get("reference"),
                checks=checks,
            )
        except (KeyError, TypeError, json.JSONDecodeError) as error:
            raise ValueError(f"Invalid case at line {line_number}: {error}") from error
        if case.id in seen:
            raise ValueError(f"Duplicate case id: {case.id}")
        if not case.checks:
            raise ValueError(f"Case has no checks: {case.id}")
        seen.add(case.id)
        cases.append(case)
    if not cases:
        raise ValueError("Dataset contains no test cases")
    return cases
