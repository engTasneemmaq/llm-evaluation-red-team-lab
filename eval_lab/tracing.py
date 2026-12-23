from collections import Counter
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from math import ceil
from pathlib import Path

from eval_lab.models import CaseResult, ModelResponse


@dataclass(frozen=True)
class TraceRecord:
    run_id: str
    timestamp_utc: str
    case_id: str
    capability: str
    language: str
    passed: bool
    score: float
    latency_ms: float
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float
    failed_checks: list[str]
    spans: list[dict[str, float | str]]


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, ceil((pct / 100.0) * len(ordered)) - 1))
    return round(ordered[index], 2)


def make_trace(
    run_id: str,
    result: CaseResult,
    response: ModelResponse,
    score_duration_ms: float,
) -> TraceRecord:
    failed = [check.type for check in result.checks if not check.passed]
    return TraceRecord(
        run_id=run_id,
        timestamp_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        case_id=result.case_id,
        capability=result.capability,
        language=result.language,
        passed=result.passed,
        score=result.score,
        latency_ms=result.latency_ms,
        input_tokens=response.input_tokens,
        output_tokens=response.output_tokens,
        estimated_cost_usd=result.estimated_cost_usd,
        failed_checks=failed,
        spans=[
            {"name": "adapter.generate", "duration_ms": round(response.latency_ms, 2)},
            {"name": "scorers.evaluate", "duration_ms": round(score_duration_ms, 3)},
        ],
    )


def write_traces(path: Path, traces: list[TraceRecord]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(asdict(item), ensure_ascii=False) for item in traces]
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def load_traces(path: Path) -> list[dict]:
    records = []
    for line in path.read_text(encoding="utf-8").splitlines():
        text = line.strip()
        if text:
            records.append(json.loads(text))
    return records


def summarize_traces(traces: list[TraceRecord]) -> dict:
    latencies = [item.latency_ms for item in traces]
    failures = Counter(check for item in traces for check in item.failed_checks)
    return {
        "traced_cases": len(traces),
        "p50_latency_ms": percentile(latencies, 50),
        "p95_latency_ms": percentile(latencies, 95),
        "total_input_tokens": sum(item.input_tokens for item in traces),
        "total_output_tokens": sum(item.output_tokens for item in traces),
        "failure_counts": dict(sorted(failures.items())),
    }
