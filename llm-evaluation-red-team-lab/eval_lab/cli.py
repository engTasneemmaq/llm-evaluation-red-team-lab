import argparse
from pathlib import Path

from eval_lab.adapters import SavedResponseAdapter
from eval_lab.dataset import load_cases
from eval_lab.mutations import mutate_cases, write_cases
from eval_lab.reporting import write_html, write_json
from eval_lab.runner import run_suite, summarize


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="llm-eval", description="Evaluate recorded LLM outputs")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="Run an evaluation suite")
    run.add_argument("dataset", type=Path)
    run.add_argument("--responses", type=Path, required=True)
    run.add_argument("--output", type=Path, default=Path("reports"))
    run.add_argument("--input-price", type=float, default=0.0)
    run.add_argument("--output-price", type=float, default=0.0)
    mutate = commands.add_parser("mutate", help="Create deterministic robustness variants")
    mutate.add_argument("dataset", type=Path)
    mutate.add_argument("--output", type=Path, required=True)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    cases = load_cases(args.dataset)
    if args.command == "mutate":
        variants = mutate_cases(cases)
        write_cases(args.output, variants)
        print(f"Wrote {len(variants)} variants to {args.output}")
        return
    adapter = SavedResponseAdapter(args.responses)
    results = run_suite(cases, adapter, args.input_price, args.output_price)
    summary = summarize(results)
    write_json(args.output / "evaluation.json", summary, results)
    write_html(args.output / "evaluation.html", summary, results)
    print(f"Evaluated {summary['cases']} cases; pass rate={summary['pass_rate']:.1%}")
    print(f"Reports: {args.output / 'evaluation.json'}, {args.output / 'evaluation.html'}")


if __name__ == "__main__":
    main()
