from dataclasses import asdict, dataclass
import json
from pathlib import Path


@dataclass(frozen=True)
class HumanLabel:
    case_id: str
    passed: bool
    note: str = ""


@dataclass(frozen=True)
class CalibrationReport:
    total_cases: int
    agreement_rate: float
    cohen_kappa: float
    precision: float
    recall: float
    f1: float
    confusion: dict[str, int]
    disagreements: list[dict[str, str | bool]]

    def to_dict(self) -> dict:
        return asdict(self)


def load_human_labels(path: Path) -> dict[str, HumanLabel]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    labels: dict[str, HumanLabel] = {}
    for case_id, entry in raw.items():
        if isinstance(entry, bool):
            labels[case_id] = HumanLabel(case_id=case_id, passed=entry)
        else:
            labels[case_id] = HumanLabel(
                case_id=case_id,
                passed=bool(entry["passed"]),
                note=str(entry.get("note", "")),
            )
    return labels


def load_report_verdicts(path: Path) -> dict[str, bool]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if "results" in payload:
        return {item["case_id"]: bool(item["passed"]) for item in payload["results"]}
    return {case_id: bool(val) for case_id, val in payload.items()}


def calibrate_verdicts(
    human_labels: dict[str, HumanLabel],
    judge_verdicts: dict[str, bool],
) -> CalibrationReport:
    shared_ids = sorted(set(human_labels) & set(judge_verdicts))
    if not shared_ids:
        raise ValueError("No overlapping case IDs between human labels and judge verdicts")

    tp = fp = tn = fn = 0
    disagreements: list[dict[str, str | bool]] = []

    for case_id in shared_ids:
        human = human_labels[case_id]
        predicted = judge_verdicts[case_id]
        if human.passed and predicted:
            tp += 1
        elif not human.passed and predicted:
            fp += 1
        elif not human.passed and not predicted:
            tn += 1
        else:
            fn += 1

        if human.passed != predicted:
            disagreements.append(
                {
                    "case_id": case_id,
                    "human_passed": human.passed,
                    "judge_passed": predicted,
                    "note": human.note,
                }
            )

    total = len(shared_ids)
    po = (tp + tn) / total
    p_human_pos = (tp + fn) / total
    p_judge_pos = (tp + fp) / total
    p_human_neg = (tn + fp) / total
    p_judge_neg = (tn + fn) / total
    pe = (p_human_pos * p_judge_pos) + (p_human_neg * p_judge_neg)

    if abs(1.0 - pe) < 1e-12:
        kappa = 1.0 if abs(po - 1.0) < 1e-12 else 0.0
    else:
        kappa = (po - pe) / (1.0 - pe)

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0

    return CalibrationReport(
        total_cases=total,
        agreement_rate=round(po, 4),
        cohen_kappa=round(kappa, 4),
        precision=round(precision, 4),
        recall=round(recall, 4),
        f1=round(f1, 4),
        confusion={"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        disagreements=disagreements,
    )
