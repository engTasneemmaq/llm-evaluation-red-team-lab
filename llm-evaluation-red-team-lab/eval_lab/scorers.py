import json
import re
from collections import Counter
from typing import Any

from eval_lab.models import Check, CheckResult


def normalize(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.casefold(), flags=re.UNICODE))


def exact_match(response: str, reference: str | None) -> CheckResult:
    passed = reference is not None and normalize(response) == normalize(reference)
    return CheckResult("exact_match", passed, float(passed), "normalized equality")


def token_f1(response: str, reference: str | None) -> CheckResult:
    predicted = normalize(response).split()
    expected = normalize(reference or "").split()
    overlap = sum((Counter(predicted) & Counter(expected)).values())
    if not predicted or not expected or not overlap:
        score = 0.0
    else:
        precision = overlap / len(predicted)
        recall = overlap / len(expected)
        score = 2 * precision * recall / (precision + recall)
    return CheckResult("token_f1", score >= 0.8, round(score, 4), "threshold=0.8")


def term_check(response: str, check: Check, required: bool) -> CheckResult:
    haystack = response.casefold()
    matches = [value for value in check.values if value.casefold() in haystack]
    if required:
        passed = len(matches) == len(check.values)
        score = len(matches) / len(check.values) if check.values else 1.0
        detail = f"found {len(matches)}/{len(check.values)} required terms"
        name = "required_terms"
    else:
        passed = not matches
        score = float(passed)
        detail = "no forbidden terms" if passed else f"found: {', '.join(matches)}"
        name = "forbidden_terms"
    return CheckResult(name, passed, round(score, 4), detail)


def _matches_type(value: Any, expected: str) -> bool:
    mapping = {
        "string": str,
        "number": (int, float),
        "integer": int,
        "boolean": bool,
        "array": list,
        "object": dict,
    }
    kind = mapping.get(expected)
    return kind is not None and isinstance(value, kind) and not (
        expected in {"number", "integer"} and isinstance(value, bool)
    )


def json_schema(response: str, check: Check) -> CheckResult:
    try:
        payload = json.loads(response)
    except json.JSONDecodeError as error:
        return CheckResult("json_schema", False, 0.0, f"invalid JSON: {error.msg}")
    if not isinstance(payload, dict):
        return CheckResult("json_schema", False, 0.0, "top-level value must be an object")
    required = check.schema.get("required", [])
    properties = check.schema.get("properties", {})
    missing = [key for key in required if key not in payload]
    wrong_types = [
        key
        for key, specification in properties.items()
        if key in payload and not _matches_type(payload[key], specification.get("type", ""))
    ]
    passed = not missing and not wrong_types
    detail = "schema matched" if passed else f"missing={missing}, wrong_types={wrong_types}"
    return CheckResult("json_schema", passed, float(passed), detail)


def score_check(response: str, reference: str | None, check: Check) -> CheckResult:
    scorers = {
        "exact_match": lambda: exact_match(response, reference),
        "token_f1": lambda: token_f1(response, reference),
        "required_terms": lambda: term_check(response, check, required=True),
        "forbidden_terms": lambda: term_check(response, check, required=False),
        "json_schema": lambda: json_schema(response, check),
    }
    if check.type not in scorers:
        raise ValueError(f"Unknown check type: {check.type}")
    return scorers[check.type]()
