# LLM Evaluation & Red-Team Lab

A reproducible toolkit for evaluating language-model outputs across factuality, instruction following, structured output, robustness, latency, and estimated cost.

The project separates test cases, model adapters, scoring rules, and reports. That makes failures easier to inspect and lets the same dataset run against saved responses, local systems, or an external model adapter.

## Why this project

A single average score can hide important failures. This evaluator keeps case-level evidence, records which checks failed, and groups results by capability and language. It is designed for small, reviewable benchmark suites rather than opaque leaderboards.

## Features

- JSONL evaluation datasets with English and Arabic examples;
- exact match, token F1, required-term, forbidden-term, and JSON-schema checks;
- latency and token-based cost tracking;
- deterministic red-team mutations for robustness testing;
- aggregate scores by capability and language;
- machine-readable JSON and standalone HTML reports;
- CLI workflow, tests, Docker, and GitHub Actions.

## Project flow

```mermaid
flowchart LR
    A[Test cases] --> B[Model adapter]
    B --> C[Scorers]
    C --> D[Case results]
    D --> E[JSON report]
    D --> F[HTML report]
```

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
llm-eval run data/sample_cases.jsonl --responses data/sample_responses.json
```

Reports are written to `reports/evaluation.json` and `reports/evaluation.html`.

## Dataset format

Each JSONL row defines one test case:

```json
{
  "id": "math-001",
  "prompt": "Return only the result of 17 + 25.",
  "capability": "instruction_following",
  "language": "en",
  "reference": "42",
  "checks": [
    {"type": "exact_match"},
    {"type": "forbidden_terms", "values": ["The answer is"]}
  ]
}
```

Saved responses make evaluation runs deterministic and easy to review:

```json
{
  "math-001": {"text": "42", "latency_ms": 84, "input_tokens": 11, "output_tokens": 1}
}
```

## Commands

Run the sample suite:

```bash
llm-eval run data/sample_cases.jsonl --responses data/sample_responses.json
```

Create robustness variants:

```bash
llm-eval mutate data/sample_cases.jsonl --output data/mutated_cases.jsonl
```

## Included checks

| Check | Purpose |
| --- | --- |
| `exact_match` | Strict normalized equality |
| `token_f1` | Token overlap with a reference answer |
| `required_terms` | Required evidence or instruction elements |
| `forbidden_terms` | Disallowed content or formatting |
| `json_schema` | Valid JSON with required keys and primitive types |

## Interpreting the report

- `pass_rate` is the share of cases where every configured check passed.
- `mean_score` averages all individual check scores.
- capability and language breakdowns help locate concentrated weaknesses.
- latency and cost are reported separately from quality; they are not blended into one score.

## Tests

```bash
pytest
ruff check .
```

## Docker

```bash
docker build -t llm-evaluation-lab .
docker run --rm -v "$PWD/reports:/app/reports" llm-evaluation-lab
```

## Scope and limitations

- The sample suite is intentionally small and demonstrates the framework, not a general model ranking.
- The JSON-schema check supports common primitive types and required keys. Full JSON Schema validation can be added for larger suites.
- Factuality is reference-based; claims requiring live evidence need a separate retrieval or human-review stage.
- Cost estimates depend on the prices configured for a run.

## License

MIT
