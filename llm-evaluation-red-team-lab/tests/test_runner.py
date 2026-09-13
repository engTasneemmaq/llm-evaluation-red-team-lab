from eval_lab.models import Check, ModelResponse
from eval_lab.models import TestCase as EvaluationCase
from eval_lab.runner import run_suite, summarize


class FixedAdapter:
    def generate(self, case: EvaluationCase) -> ModelResponse:
        return ModelResponse("42", latency_ms=100, input_tokens=20, output_tokens=1)


def test_runner_scores_and_summarizes_suite() -> None:
    case = EvaluationCase("one", "17 + 25", "math", "en", "42", [Check("exact_match")])
    results = run_suite([case], FixedAdapter(), 1.0, 2.0)
    summary = summarize(results)
    assert results[0].passed
    assert summary["pass_rate"] == 1.0
    assert summary["mean_latency_ms"] == 100
    assert results[0].estimated_cost_usd == 0.000022
