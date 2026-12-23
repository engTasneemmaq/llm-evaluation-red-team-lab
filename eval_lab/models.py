from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Check:
    type: str
    values: list[str] = field(default_factory=list)
    schema: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TestCase:
    id: str
    prompt: str
    capability: str
    language: str
    reference: str | None
    checks: list[Check]


@dataclass(frozen=True)
class ModelResponse:
    text: str
    latency_ms: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0


@dataclass(frozen=True)
class CheckResult:
    type: str
    passed: bool
    score: float
    detail: str


@dataclass(frozen=True)
class CaseResult:
    case_id: str
    capability: str
    language: str
    prompt: str
    response: str
    passed: bool
    score: float
    latency_ms: float
    estimated_cost_usd: float
    checks: list[CheckResult]
