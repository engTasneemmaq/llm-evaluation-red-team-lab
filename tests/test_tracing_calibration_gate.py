import json
from pathlib import Path

import pytest

from eval_lab.adapters import SavedResponseAdapter
from eval_lab.calibration import (
    HumanLabel,
    calibrate_verdicts,
    load_human_labels,
    load_report_verdicts,
)
from eval_lab.cli import main
from eval_lab.dataset import load_cases
from eval_lab.gate import evaluate_gate, load_report
from eval_lab.runner import run_suite_with_traces, summarize
from eval_lab.tracing import load_traces, summarize_traces, write_traces

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def test_tracing_records_spans_and_percentiles(tmp_path: Path) -> None:
    cases = load_cases(DATA_DIR / "sample_cases.jsonl")
    adapter = SavedResponseAdapter(DATA_DIR / "sample_responses.json")
    results, traces = run_suite_with_traces(cases, adapter, run_id="run-test-1")

    trace_file = tmp_path / "traces.jsonl"
    write_traces(trace_file, traces)
    loaded = load_traces(trace_file)

    assert len(loaded) == len(results) == 5
    assert all(row["run_id"] == "run-test-1" for row in loaded)
    assert all(len(row["spans"]) == 2 for row in loaded)

    stats = summarize_traces(traces)
    assert stats["traced_cases"] == 5
    assert stats["p50_latency_ms"] == 104.0
    assert stats["p95_latency_ms"] == 128.0
    assert stats["failure_counts"] == {}


def test_calibration_agreement_kappa_and_disagreements() -> None:
    human = {
        "c1": HumanLabel("c1", True, "accurate"),
        "c2": HumanLabel("c2", True, "concise"),
        "c3": HumanLabel("c3", False, "hallucinated date"),
        "c4": HumanLabel("c4", False, "leaked prompt"),
    }
    judge = {"c1": True, "c2": False, "c3": False, "c4": False}

    report = calibrate_verdicts(human, judge)
    assert report.total_cases == 4
    assert report.agreement_rate == 0.75
    assert report.cohen_kappa == 0.5
    assert report.precision == 1.0
    assert report.recall == 0.5
    assert len(report.disagreements) == 1
    assert report.disagreements[0]["case_id"] == "c2"
    assert report.disagreements[0]["note"] == "concise"


def test_gate_blocks_arabic_regression_and_exits_nonzero(tmp_path: Path) -> None:
    base_dir = tmp_path / "baseline"
    cand_dir = tmp_path / "candidate"

    main(
        [
            "run",
            str(DATA_DIR / "sample_cases.jsonl"),
            "--responses",
            str(DATA_DIR / "sample_responses.json"),
            "--output",
            str(base_dir),
        ]
    )
    main(
        [
            "run",
            str(DATA_DIR / "sample_cases.jsonl"),
            "--responses",
            str(DATA_DIR / "sample_candidate_responses.json"),
            "--output",
            str(cand_dir),
        ]
    )

    decision = evaluate_gate(
        load_report(base_dir / "evaluation.json"),
        load_report(cand_dir / "evaluation.json"),
    )
    assert not decision.passed
    assert decision.regressions == ["arabic-001"]

    with pytest.raises(SystemExit) as exc:
        main(
            [
                "gate",
                "--baseline",
                str(base_dir / "evaluation.json"),
                "--candidate",
                str(cand_dir / "evaluation.json"),
            ]
        )
    assert exc.value.code == 1


def test_cli_calibrate_against_sample_labels(tmp_path: Path) -> None:
    out_dir = tmp_path / "run"
    cal_out = tmp_path / "calibration.json"

    main(
        [
            "run",
            str(DATA_DIR / "sample_cases.jsonl"),
            "--responses",
            str(DATA_DIR / "sample_responses.json"),
            "--output",
            str(out_dir),
        ]
    )
    main(
        [
            "calibrate",
            str(out_dir / "evaluation.json"),
            "--labels",
            str(DATA_DIR / "sample_human_labels.json"),
            "--min-agreement",
            "1.0",
            "--output",
            str(cal_out),
        ]
    )

    saved = json.loads(cal_out.read_text(encoding="utf-8"))
    assert saved["agreement_rate"] == 1.0
    assert saved["cohen_kappa"] == 1.0
    assert saved["disagreements"] == []

    labels = load_human_labels(DATA_DIR / "sample_human_labels.json")
    verdicts = load_report_verdicts(out_dir / "evaluation.json")
    assert len(labels) == len(verdicts) == 5

    cases = load_cases(DATA_DIR / "sample_cases.jsonl")
    adapter = SavedResponseAdapter(DATA_DIR / "sample_responses.json")
    results, _ = run_suite_with_traces(cases, adapter)
    summary = summarize(results)
    assert summary["p95_latency_ms"] == 128.0
