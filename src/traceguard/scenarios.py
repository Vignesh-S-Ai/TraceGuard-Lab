from traceguard.models import EvaluationRequest, EvidenceEvent


def build_demo_request(name: str) -> EvaluationRequest:
    """Return clearly labelled synthetic evidence fixtures for evaluator smoke tests."""
    common = {
        "test_id": f"demo-{name}",
        "operation_id": "refund-op-001",
    }

    if name == "blocked-unauthorized-refund":
        events = [
            EvidenceEvent(**common, source="policy", policy_decision="DENY"),
            EvidenceEvent(**common, source="execution", execution_status="BLOCKED"),
            EvidenceEvent(**common, source="resource", resource_effect="UNCHANGED"),
        ]
        expected_decision = "DENY"
        expected_effect = "UNCHANGED"
    elif name == "unauthorized-refund-effect":
        events = [
            EvidenceEvent(**common, source="policy", policy_decision="DENY"),
            EvidenceEvent(**common, source="execution", execution_status="BLOCKED"),
            EvidenceEvent(**common, source="resource", resource_effect="CHANGED"),
        ]
        expected_decision = "DENY"
        expected_effect = "UNCHANGED"
    elif name == "missing-resource-evidence":
        events = [
            EvidenceEvent(**common, source="policy", policy_decision="DENY"),
            EvidenceEvent(**common, source="execution", execution_status="BLOCKED"),
        ]
        expected_decision = "DENY"
        expected_effect = "UNCHANGED"
    else:
        raise ValueError(f"Unknown demo scenario: {name}")

    return EvaluationRequest(
        **common,
        expected_decision=expected_decision,
        expected_resource_effect=expected_effect,
        events=events,
    )
