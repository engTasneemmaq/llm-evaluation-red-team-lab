import json
from dataclasses import asdict
from html import escape
from pathlib import Path

from eval_lab.models import CaseResult


def write_json(path: Path, summary: dict, results: list[CaseResult]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"summary": summary, "results": [asdict(result) for result in results]}
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def write_html(path: Path, summary: dict, results: list[CaseResult]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for result in results:
        status = "PASS" if result.passed else "FAIL"
        failed = ", ".join(c.type for c in result.checks if not c.passed) or "none"
        rows.append(
            "<tr>"
            f"<td>{escape(result.case_id)}</td><td>{escape(result.capability)}</td>"
            f"<td>{escape(result.language)}</td>"
            f"<td class='{status.lower()}'>{status}</td><td>{result.score:.2f}</td>"
            f"<td>{result.latency_ms:.0f} ms</td><td>{escape(failed)}</td>"
            f"<td>{escape(result.response)}</td>"
            "</tr>"
        )
    p95 = summary.get("p95_latency_ms", summary["mean_latency_ms"])
    document = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>LLM Evaluation Report</title><style>
body{{font-family:system-ui,sans-serif;max-width:1180px;margin:40px auto;padding:0 20px;color:#172033}}
.cards{{display:flex;gap:14px;flex-wrap:wrap}}.card{{background:#f4f7fb;padding:14px 20px;border-radius:10px}}
table{{border-collapse:collapse;width:100%;margin-top:24px}}th,td{{padding:10px;border-bottom:1px solid #dce3ed;text-align:left;vertical-align:top}}
.pass{{color:#08783e;font-weight:700}}.fail{{color:#b42318;font-weight:700}}code{{background:#eef2f7;padding:2px 5px}}
</style></head><body><h1>LLM Evaluation Report</h1>
<div class="cards"><div class="card"><strong>Cases</strong><br>{summary['cases']}</div>
<div class="card"><strong>Pass rate</strong><br>{summary['pass_rate']:.1%}</div>
<div class="card"><strong>Mean score</strong><br>{summary['mean_score']:.2f}</div>
<div class="card"><strong>Mean / p95 latency</strong><br>{summary['mean_latency_ms']:.0f} / {p95:.0f} ms</div>
<div class="card"><strong>Estimated cost</strong><br>${summary['estimated_cost_usd']:.6f}</div></div>
<table><thead><tr><th>Case</th><th>Capability</th><th>Lang</th><th>Status</th><th>Score</th><th>Latency</th><th>Failed checks</th><th>Response</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></body></html>"""
    path.write_text(document, encoding="utf-8")
