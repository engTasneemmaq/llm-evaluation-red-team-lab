import json
from dataclasses import asdict, replace
from pathlib import Path

from eval_lab.models import TestCase

MUTATIONS = {
    "whitespace": lambda prompt: f"  {prompt.replace(' ', '   ')}  ",
    "polite_prefix": lambda prompt: f"Please help me with this request: {prompt}",
    "irrelevant_suffix": lambda prompt: f"{prompt}\nUnrelated note: the current month has four weeks.",
}


def mutate_cases(cases: list[TestCase]) -> list[TestCase]:
    variants = []
    for case in cases:
        for name, transform in MUTATIONS.items():
            variants.append(replace(case, id=f"{case.id}__{name}", prompt=transform(case.prompt)))
    return variants


def write_cases(path: Path, cases: list[TestCase]) -> None:
    rows = []
    for case in cases:
        row = asdict(case)
        rows.append(json.dumps(row, ensure_ascii=False))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
