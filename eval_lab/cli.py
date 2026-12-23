import argparse
import json
from pathlib import Path
import sys

from eval_lab.adapters import SavedResponseAdapter
from eval_lab.calibration import calibrate_verdicts, load_human_labels, load_report_verdicts
from eval_lab.dataset import load_cases
from eval_lab.gate import evaluate_gate, load_report
from eval_lab.mutations import mutate_cases, write_cases
from eval_lab.reporting import write_html, write_json
from eval_lab.runner import run_suite_with_traces, summarize
from eval_lab.tracing import summarize_traces, write_traces


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="llm-eval", description="Evaluate recorded LLM outputs")
    commands = parser.add_subparsers(dest="command", required=True)

    run = commands.add_parser("run", help="Run an evaluation suite and emit reports + traces")
    run.add_argument("dataset", type=Path)
    run.add_argument("--responses", type=Path, required=True)
    run.add_argument("--output", type=Path, default=Path("reports"))
    run.add_argument("--input-price", type=float, default=0.0)
    run.add_argument("--output-price", type=float, default=0.0)
    run.add_argument("--run-id", type=str, default=None)

    mutate = commands.add_parser("mutate", help="Create deterministic robustness variants")
    mutate.add_argument("dataset", type=Path)
    mutate.add_argument("--output", type=Path, required=True)

    calibrate = commands.add_parser(
        "calibrate", help="Compare automated verdicts against human labels"
    )
    calibrate.add_argument("report", type=Path, help="Path to evaluation.json or verdicts JSON")
    calibrate.add_argument("--labels", type=Path, required=True, help="Path to human labels JSON")
    calibrate.add_argument("--output", type=Path, default=None, help="Optional JSON output path")
    calibrate.add_argument(
        "--min-agreement",
        type=float,
        default=None,
        help="Fail with exit code 1 if agreement rate falls below this value (0.0 to 1.0)",
    )

    gate = commands.add_parser("gate", help="Compare baseline vs candidate reports for CI gating")
    gate.add_argument("--baseline", type=Path, required=True)
    gate.add_argument("--candidate", type=Path, required=True)
    gate.add_argument("--min-pass-rate", type=float, default=None)
    gate.add_argument("--max-pass-rate-drop", type=float, default=0.0)
    gate.add_argument("--max-p95-latency-ms", type=float, default=None)
    gate.add_argument("--max-cost-usd", type=float, default=None)
    gate.add_argument(
        "--allow-case-regressions",
        action="store_true",
        help="Only check aggregate thresholds instead of blocking individual case regressions",
    )
    gate.add_argument("--output", type=Path, default=None, help="Optional gate decision JSON path")
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)

    if args.command == "mutate":
        cases = load_cases(args.dataset)
        variants = mutate_cases(cases)
        write_cases(args.output, variants)
        print(f"Wrote {len(variants)} variants to {args.output}")
        return

    if args.command == "calibrate":
        labels = load_human_labels(args.labels)
        verdicts = load_report_verdicts(args.report)
        report = calibrate_verdicts(labels, verdicts)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")
        print(
            f"Calibrated {report.total_cases} cases: "
            f"agreement={report.agreement_rate:.1%}, kappa={report.cohen_kappa:.3f}, "
            f"f1={report.f1:.3f}, disagreements={len(report.disagreements)}"
        )
        if args.min_agreement is not None and report.agreement_rate < args.min_agreement:
            sys.exit(1)
        return

    if args.command == "gate":
        baseline = load_report(args.baseline)
        candidate = load_report(args.candidate)
        decision = evaluate_gate(
            baseline,
            candidate,
            min_pass_rate=args.min_pass_rate,
            max_pass_rate_drop=args.max_pass_rate_drop,
            max_p95_latency_ms=args.max_p95_latency_ms,
            max_cost_usd=args.max_cost_usd,
            block_case_regressions=not args.allow_case_regressions,
        )
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(decision.to_dict(), indent=2), encoding="utf-8")
        status = "PASS" if decision.passed else "FAIL"
        print(
            f"Gate {status}: baseline={decision.baseline_pass_rate:.1%}, "
            f"candidate={decision.candidate_pass_rate:.1%}, "
            f"regressions={len(decision.regressions)}"
        )
        for reason in decision.reasons:
            print(f"  - {reason}")
        if not decision.passed:
            sys.exit(1)
        return

    cases = load_cases(args.dataset)
    adapter = SavedResponseAdapter(args.responses)
    results, traces = run_suite_with_traces(
        cases, adapter, args.input_price, args.output_price, run_id=args.run_id
    )
    summary = summarize(results)
    trace_stats = summarize_traces(traces)
    write_json(args.output / "evaluation.json", summary, results)
    write_html(args.output / "evaluation.html", summary, results)
    write_traces(args.output / "traces.jsonl", traces)
    print(
        f"Evaluated {summary['cases']} cases; pass rate={summary['pass_rate']:.1%}, "
        f"p95={trace_stats['p95_latency_ms']:.0f} ms"
    )
    print(
        f"Artifacts: {args.output / 'evaluation.json'}, "
        f"{args.output / 'evaluation.html'}, {args.output / 'traces.jsonl'}"
    )


if __name__ == "__main__":
    main()
