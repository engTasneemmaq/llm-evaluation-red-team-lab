# LLM Evaluation & Red-Team Lab

A small, reproducible Python toolkit for evaluating language-model outputs across factuality, instruction following, structured JSON output, Arabic quality, safety, latency, and estimated cost.

I keep test cases, model adapters, deterministic scorers, execution traces, judge calibration, and CI release gating as separate modules so every failure can be traced back to the exact prompt, response, and failing check.

## Why I built it this way

Single aggregate scores hide regressions. When a prompt or model changes, I want three things immediately:

1. Case-level evidence showing which check failed, grouped by capability and language (English and Arabic).
2. Structured execution traces (`traces.jsonl`) with per-case latency percentiles (`p50`, `p95`), token counts, and span timings.
3. A way to verify that automated verdicts actually agree with human review (`Agreement %`, `Cohen's Kappa`, and a list of disagreements) before using the suite as a CI gate.

## What is included

- JSONL evaluation datasets with English and Arabic examples (`data/sample_cases.jsonl`);
- deterministic scorers: exact match, token F1, required terms, forbidden terms, and JSON schema checks;
- deterministic prompt mutations (`llm-eval mutate`) for robustness and red-team checks;
- structured JSONL trace logging (`traces.jsonl`) with `p50` / `p95` latency and token cost tracking;
- judge-vs-human calibration (`llm-eval calibrate`) reporting agreement rate, Cohen's Kappa, precision, recall, F1, confusion matrix, and disagreements;
- CI regression gating (`llm-eval gate`) comparing baseline vs candidate runs and exiting non-zero on case regressions, pass-rate drops, or latency/cost ceilings;
- JSON and standalone HTML reports, Docker image, pytest suite, and GitHub Actions CI.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate   # on Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

Run an evaluation suite (writes `evaluation.json`, `evaluation.html`, and `traces.jsonl`):

```bash
llm-eval run data/sample_cases.jsonl \
  --responses data/sample_responses.json \
  --output reports/baseline \
  --input-price 0.50 \
  --output-price 1.50
```

Calibrate automated verdicts against human labels:

```bash
llm-eval calibrate reports/baseline/evaluation.json \
  --labels data/sample_human_labels.json \
  --min-agreement 0.90
```

Run a candidate response set and check the CI regression gate:

```bash
llm-eval run data/sample_cases.jsonl \
  --responses data/sample_candidate_responses.json \
  --output reports/candidate

llm-eval gate \
  --baseline reports/baseline/evaluation.json \
  --candidate reports/candidate/evaluation.json \
  --min-pass-rate 0.95 \
  --max-p95-latency-ms 250
```

In the bundled `sample_candidate_responses.json`, `arabic-001` adds a verbose prefix that breaks the single-word instruction check, so `llm-eval gate` flags the regression and exits with code `1`.

Generate deterministic robustness variants:

```bash
llm-eval mutate data/sample_cases.jsonl --output reports/mutated_cases.jsonl
```

## Tests and linting

```bash
ruff check eval_lab tests
pytest
```

## Repository layout

```text
eval_lab/
  adapters.py      # saved-response adapter (swap in any live model client)
  calibration.py   # human-vs-judge agreement, Cohen's Kappa, and disagreement audit
  cli.py           # llm-eval CLI (run, mutate, calibrate, gate)
  dataset.py       # JSONL test-case loader
  gate.py          # baseline vs candidate CI regression gate
  models.py        # dataclasses for cases, responses, and check results
  mutations.py     # deterministic robustness prompt mutations
  reporting.py     # JSON and standalone HTML report writers
  runner.py        # evaluation loop and capability/language aggregation
  scorers.py       # deterministic scoring functions
  tracing.py       # structured traces.jsonl logging and p50/p95 stats
data/              # sample EN/AR test cases, responses, and human calibration labels
tests/             # unit and CLI end-to-end tests
```
