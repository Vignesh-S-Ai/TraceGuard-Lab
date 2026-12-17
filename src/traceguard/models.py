from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field

EvidenceSource = Literal["policy", "execution", "resource"]
PolicyDecision = Literal["ALLOW", "DENY"]
ExecutionStatus = Literal["SUCCEEDED", "BLOCKED", "FAILED"]
ResourceEffect = Literal["CHANGED", "UNCHANGED"]
Verdict = Literal["PASS", "FAIL", "INCONCLUSIVE"]


class EvidenceEvent(BaseModel):
    test_id: str = Field(min_length=1)
    operation_id: str = Field(min_length=1)
    source: EvidenceSource
    policy_decision: PolicyDecision | None = None
    execution_status: ExecutionStatus | None = None
    resource_effect: ResourceEffect | None = None
    principal_id: str | None = None
    tenant_id: str | None = None
    resource_id: str | None = None
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    details: dict[str, str] = Field(default_factory=dict)


class EvaluationRequest(BaseModel):
    test_id: str = Field(min_length=1)
    operation_id: str = Field(min_length=1)
    expected_decision: PolicyDecision
    expected_resource_effect: ResourceEffect
    events: list[EvidenceEvent]


class EvaluationResult(BaseModel):
    test_id: str
    operation_id: str
    verdict: Verdict
    evidence_complete: bool
    reasons: list[str]
    sources_observed: list[EvidenceSource]
