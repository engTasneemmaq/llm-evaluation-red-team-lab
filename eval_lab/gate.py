from dataclasses import asdict, dataclass
import json
from pathlib import Path


@dataclass(frozen=True)
class GateDecision:
    passed: bool
    baseline_pass_rate: float
    candidate_pass_rate: float
    pass_rate_delta: float
    regressions: list[str]
    improvements: list[str]
    reasons: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


def load_report(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def evaluate_gate(
    baseline: dict,
    candidate: dict,
    min_pass_rate: float | None = None,
    max_pass_rate_drop: float = 0.0,
    max_p95_latency_ms: float | None = None,
    max_cost_usd: float | None = None,
    block_case_regressions: bool = True,
) -> GateDecision:
    base_summary = baseline["summary"]
    cand_summary = candidate["summary"]

    base_map = {item["case_id"]: bool(item["passed"]) for item in baseline["results"]}
    cand_map = {item["case_id"]: bool(item["passed"]) for item in candidate["results"]}

    regressions = sorted(
        cid for cid in set(base_map) & set(cand_map) if base_map[cid] and not cand_map[cid]
    )
    improvements = sorted(
        cid for cid in set(base_map) & set(cand_map) if not base_map[cid] and cand_map[cid]
    )

    base_rate = float(base_summary["pass_rate"])
    cand_rate = float(cand_summary["pass_rate"])
    delta = round(cand_rate - base_rate, 4)

    reasons: list[str] = []
    if block_case_regressions and regressions:
        reasons.append(f"Case regressions detected: {', '.join(regressions)}")
    if (base_rate - cand_rate) > max_pass_rate_drop + 1e-9:
        reasons.append(
            f"Pass rate dropped by {base_rate - cand_rate:.1%} (limit {max_pass_rate_drop:.1%})"
        )
    if min_pass_rate is not None and cand_rate < min_pass_rate:
        reasons.append(f"Pass rate {cand_rate:.1%} is below minimum {min_pass_rate:.1%}")
    if max_p95_latency_ms is not None:
        cand_p95 = float(cand_summary.get("p95_latency_ms", cand_summary.get("mean_latency_ms", 0)))
        if cand_p95 > max_p95_latency_ms:
            reasons.append(
                f"p95 latency {cand_p95:.1f} ms exceeds ceiling {max_p95_latency_ms:.1f} ms"
            )
    if max_cost_usd is not None:
        cand_cost = float(cand_summary.get("estimated_cost_usd", 0.0))
        if cand_cost > max_cost_usd:
            reasons.append(f"Estimated cost ${cand_cost:.6f} exceeds ceiling ${max_cost_usd:.6f}")

    return GateDecision(
        passed=not reasons,
        baseline_pass_rate=base_rate,
        candidate_pass_rate=cand_rate,
        pass_rate_delta=delta,
        regressions=regressions,
        improvements=improvements,
        reasons=reasons,
    )
