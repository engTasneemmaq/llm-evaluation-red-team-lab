from collections import defaultdict
from statistics import mean
from typing import Protocol

from eval_lab.models import CaseResult, ModelResponse, TestCase
from eval_lab.scorers import score_check


class Adapter(Protocol):
    def generate(self, case: TestCase) -> ModelResponse: ...


def estimate_cost(
    response: ModelResponse, input_price_per_million: float, output_price_per_million: float
) -> float:
    return (
        response.input_tokens * input_price_per_million
        + response.output_tokens * output_price_per_million
    ) / 1_000_000


def run_suite(
    cases: list[TestCase],
    adapter: Adapter,
    input_price_per_million: float = 0.0,
    output_price_per_million: float = 0.0,
) -> list[CaseResult]:
    results = []
    for case in cases:
        response = adapter.generate(case)
        checks = [score_check(response.text, case.reference, check) for check in case.checks]
        results.append(
            CaseResult(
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

    return {
        **metrics(results),
        "mean_latency_ms": round(mean(item.latency_ms for item in results), 2),
        "estimated_cost_usd": round(sum(item.estimated_cost_usd for item in results), 8),
        "by_capability": {name: metrics(items) for name, items in sorted(grouped.items())},
        "by_language": {name: metrics(items) for name, items in sorted(languages.items())},
    }
