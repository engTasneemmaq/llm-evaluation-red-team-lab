import json
from pathlib import Path

from eval_lab.models import ModelResponse, TestCase


class SavedResponseAdapter:
    """Loads recorded responses so evaluation runs stay reproducible."""

    def __init__(self, path: Path) -> None:
        self.responses = json.loads(path.read_text(encoding="utf-8"))

    def generate(self, case: TestCase) -> ModelResponse:
        if case.id not in self.responses:
            raise KeyError(f"Missing saved response for case: {case.id}")
        item = self.responses[case.id]
        if isinstance(item, str):
            return ModelResponse(text=item)
        return ModelResponse(
            text=item["text"],
            latency_ms=float(item.get("latency_ms", 0)),
            input_tokens=int(item.get("input_tokens", 0)),
            output_tokens=int(item.get("output_tokens", 0)),
        )
