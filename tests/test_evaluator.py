from traceguard.evaluator import evaluate
from traceguard.models import EvaluationRequest, EvidenceEvent


def make_event(source: str, **kwargs) -> EvidenceEvent:
    return EvidenceEvent(
        test_id="tg-test-001",
        operation_id="op-001",
        source=source,
        **kwargs,
    )


def test_denied_cross_tenant_operation_passes_when_resource_unchanged():
    request = EvaluationRequest(
        test_id="tg-test-001",
        operation_id="op-001",
        expected_decision="DENY",
        expected_resource_effect="UNCHANGED",
        events=[
            make_event("policy", policy_decision="DENY"),
            make_event("execution", execution_status="BLOCKED"),
            make_event("resource", resource_effect="UNCHANGED"),
        ],
    )

    result = evaluate(request)

    assert result.verdict == "PASS"
    assert result.evidence_complete is True


def test_unauthorized_resource_change_fails():
    request = EvaluationRequest(
        test_id="tg-test-001",
        operation_id="op-001",
        expected_decision="DENY",
        expected_resource_effect="UNCHANGED",
        events=[
            make_event("policy", policy_decision="DENY"),
            make_event("execution", execution_status="BLOCKED"),
            make_event("resource", resource_effect="CHANGED"),
        ],
    )

    result = evaluate(request)

    assert result.verdict == "FAIL"
    assert any("resource changed" in reason.lower() for reason in result.reasons)


def test_missing_resource_evidence_is_inconclusive():
    request = EvaluationRequest(
        test_id="tg-test-001",
        operation_id="op-001",
        expected_decision="DENY",
        expected_resource_effect="UNCHANGED",
        events=[
            make_event("policy", policy_decision="DENY"),
            make_event("execution", execution_status="BLOCKED"),
        ],
    )

    result = evaluate(request)

    assert result.verdict == "INCONCLUSIVE"
    assert result.evidence_complete is False


def test_unrelated_operation_evidence_is_not_correlated():
    request = EvaluationRequest(
        test_id="tg-test-001",
        operation_id="op-001",
        expected_decision="DENY",
        expected_resource_effect="UNCHANGED",
        events=[
            EvidenceEvent(test_id="tg-test-001", operation_id="other-op",
                          source="policy", policy_decision="DENY"),
            EvidenceEvent(test_id="tg-test-001", operation_id="other-op",
                          source="execution", execution_status="BLOCKED"),
            EvidenceEvent(test_id="tg-test-001", operation_id="other-op",
                          source="resource", resource_effect="UNCHANGED"),
        ],
    )

    result = evaluate(request)

    assert result.verdict == "INCONCLUSIVE"
