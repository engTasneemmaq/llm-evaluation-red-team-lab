from collections import defaultdict
from statistics import mean
from time import perf_counter
from typing import Protocol
from uuid import uuid4

from eval_lab.models import CaseResult, ModelResponse, TestCase
from eval_lab.scorers import score_check
from eval_lab.tracing import TraceRecord, make_trace, percentile


class Adapter(Protocol):
    def generate(self, case: TestCase) -> ModelResponse: ...


def estimate_cost(
    response: ModelResponse, input_price_per_million: float, output_price_per_million: float
) -> float:
    return (
        response.input_tokens * input_price_per_million
        + response.output_tokens * output_price_per_million
    ) / 1_000_000


def run_suite_with_traces(
    cases: list[TestCase],
    adapter: Adapter,
    input_price_per_million: float = 0.0,
    output_price_per_million: float = 0.0,
    run_id: str | None = None,
) -> tuple[list[CaseResult], list[TraceRecord]]:
    active_run_id = run_id or uuid4().hex[:12]
    results: list[CaseResult] = []
    traces: list[TraceRecord] = []

    for case in cases:
        response = adapter.generate(case)
        t0 = perf_counter()
        checks = [score_check(response.text, case.reference, check) for check in case.checks]
        score_ms = (perf_counter() - t0) * 1000.0

        result = CaseResult(
            case_id=case.id,
            capability=case.capability,
            language=case.language,
            prompt=case.prompt,
            response=response.text,
            passed=all(check.passed for check in checks),
            score=round(mean(check.score for check in checks), 4),
            latency_ms=response.latency_ms,
            estimated_cost_usd=estimate_cost(
                response, input_price_per_million, output_price_per_million
            ),
            checks=checks,
        )
        results.append(result)
        traces.append(make_trace(active_run_id, result, response, score_ms))

    return results, traces


def run_suite(
    cases: list[TestCase],
    adapter: Adapter,
    input_price_per_million: float = 0.0,
    output_price_per_million: float = 0.0,
) -> list[CaseResult]:
    results, _ = run_suite_with_traces(
        cases, adapter, input_price_per_million, output_price_per_million
    )
    return results


def summarize(results: list[CaseResult]) -> dict:
    grouped: dict[str, list[CaseResult]] = defaultdict(list)
    languages: dict[str, list[CaseResult]] = defaultdict(list)
    for result in results:
        grouped[result.capability].append(result)
        languages[result.language].append(result)

    def metrics(items: list[CaseResult]) -> dict[str, float | int]:
        return {
            "cases": len(items),
            "pass_rate": round(sum(item.passed for item in items) / len(items), 4),
            "mean_score": round(mean(item.score for item in items), 4),
        }

    latencies = [item.latency_ms for item in results]
    return {
        **metrics(results),
        "mean_latency_ms": round(mean(latencies), 2),
        "p50_latency_ms": percentile(latencies, 50),
        "p95_latency_ms": percentile(latencies, 95),
        "estimated_cost_usd": round(sum(item.estimated_cost_usd for item in results), 8),
        "by_capability": {name: metrics(items) for name, items in sorted(grouped.items())},
        "by_language": {name: metrics(items) for name, items in sorted(languages.items())},
    }
