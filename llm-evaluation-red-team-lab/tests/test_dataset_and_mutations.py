from pathlib import Path

import pytest

from eval_lab.dataset import load_cases
from eval_lab.mutations import mutate_cases


def test_load_and_mutate_cases(tmp_path: Path) -> None:
    dataset = tmp_path / "cases.jsonl"
    dataset.write_text(
        '{"id":"a","prompt":"Answer this","capability":"qa","checks":[{"type":"exact_match"}]}\n',
        encoding="utf-8",
    )
    cases = load_cases(dataset)
    variants = mutate_cases(cases)
    assert len(variants) == 3
    assert all(item.id.startswith("a__") for item in variants)


def test_duplicate_ids_are_rejected(tmp_path: Path) -> None:
    dataset = tmp_path / "cases.jsonl"
    row = '{"id":"a","prompt":"Answer","capability":"qa","checks":[{"type":"exact_match"}]}\n'
    dataset.write_text(row + row, encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate"):
        load_cases(dataset)
