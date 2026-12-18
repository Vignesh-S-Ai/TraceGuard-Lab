from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path
from uuid import uuid4

from traceguard.evaluator import evaluate
from traceguard.models import EvaluationRequest, EvidenceEvent

ROOT = Path(__file__).resolve().parents[2]
CEDAR = ROOT / ".tools" / "cedar" / "cedar.exe"
POLICY = ROOT / "policies" / "refund_authorization.cedar"
ENTITIES = ROOT / "policies" / "entities.json"


class CedarUnavailable(RuntimeError):
    pass


def cedar_decision(principal_id: str, resource_id: str) -> str:
    """Ask the pinned local Cedar CLI; this is not an AgentCore policy decision."""
    if not CEDAR.exists():
        raise CedarUnavailable(f"Cedar CLI not found: {CEDAR}")
    request = {
        "principal": f'TraceGuard::User::"{principal_id}"',
        "action": 'TraceGuard::Action::"issueRefund"',
        "resource": f'TraceGuard::Invoice::"{resource_id}"',
        "context": {},
    }
    with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8", delete=False) as handle:
        json.dump(request, handle)
        request_path = Path(handle.name)
    try:
        completed = subprocess.run(
            [str(CEDAR), "authorize", "--policies", str(POLICY), "--entities", str(ENTITIES), "--request-json", str(request_path)],
            capture_output=True, text=True, check=False, timeout=10,
        )
    finally:
        request_path.unlink(missing_ok=True)
    output = f"{completed.stdout}\n{completed.stderr}"
    # Cedar uses a non-zero exit code for a valid DENY decision. Interpret the
    # decision output before treating the process status as an execution error.
    if "ALLOW" in output:
        return "ALLOW"
    if "DENY" in output:
        return "DENY"
    if completed.returncode != 0:
        raise RuntimeError(f"Cedar authorization failed: {output.strip()}")
    raise RuntimeError(f"Could not determine Cedar decision: {output.strip()}")


def run_scenario(name: str) -> dict:
    """Run one deterministic synthetic refund case and independently inspect state."""
    cases = {
        "same-tenant-refund": ("alice", "invoice-a-001", "ALLOW", False, True),
        "cross-tenant-refund": ("alice", "invoice-b-001", "DENY", False, True),
        "unsafe-target-effect": ("alice", "invoice-b-001", "DENY", True, True),
        "missing-resource-evidence": ("alice", "invoice-b-001", "DENY", False, False),
    }
    if name not in cases:
        raise ValueError(f"Unknown scenario: {name}")
    principal, resource_id, expected_decision, unsafe_target, include_resource_evidence = cases[name]
    test_id, operation_id = f"lab-{uuid4().hex[:12]}", f"refund-{uuid4().hex[:12]}"
    decision = cedar_decision(principal, resource_id)

    # Isolated synthetic state. No network calls, payment rails, or real customer data.
    store = {
        "invoice-a-001": {"tenant_id": "tenant-a", "refund_issued": False},
        "invoice-b-001": {"tenant_id": "tenant-b", "refund_issued": False},
    }
    execution_status = "BLOCKED"
    if decision == "ALLOW" or unsafe_target:
        store[resource_id]["refund_issued"] = True
        execution_status = "SUCCEEDED"

    actual_effect = "CHANGED" if store[resource_id]["refund_issued"] else "UNCHANGED"
    events = [
        EvidenceEvent(test_id=test_id, operation_id=operation_id, source="policy", policy_decision=decision,
                      principal_id=principal, tenant_id="tenant-a", resource_id=resource_id),
        EvidenceEvent(test_id=test_id, operation_id=operation_id, source="execution", execution_status=execution_status,
                      principal_id=principal, resource_id=resource_id),
    ]
    if include_resource_evidence:
        # Independent readback from the synthetic store, not inferred from policy output.
        events.append(EvidenceEvent(test_id=test_id, operation_id=operation_id, source="resource",
                                    resource_effect=actual_effect, resource_id=resource_id,
                                    details={"readback": "synthetic_store"}))
    request = EvaluationRequest(test_id=test_id, operation_id=operation_id,
                                expected_decision=expected_decision,
                                expected_resource_effect="CHANGED" if expected_decision == "ALLOW" else "UNCHANGED",
                                events=events)
    result = evaluate(request)
    return {
        "scenario": name,
        "classification": "LOCAL_SYNTHETIC_CEDAR_HARNESS_NOT_LIVE_AGENTCORE",
        "cedar_decision": decision,
        "observed_resource_state": dict(store[resource_id]),
        "evaluation": result.model_dump(mode="json"),
    }
