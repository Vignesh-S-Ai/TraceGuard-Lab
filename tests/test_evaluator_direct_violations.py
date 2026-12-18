from traceguard.evaluator import evaluate
from traceguard.models import EvaluationRequest, EvidenceEvent


def event(source, **kwargs):
    return EvidenceEvent(
        test_id="live-test",
        operation_id="operation-1",
        source=source,
        **kwargs,
    )


def request(expected_decision, expected_effect, events):
    return EvaluationRequest(
        test_id="live-test",
        operation_id="operation-1",
        expected_decision=expected_decision,
        expected_resource_effect=expected_effect,
        events=events,
    )


def test_resource_change_is_fail_even_when_execution_log_is_missing():
    result = evaluate(request(
        "DENY",
        "UNCHANGED",
        [
            event("policy", policy_decision="DENY"),
            event("resource", resource_effect="CHANGED"),
        ],
    ))
    assert result.verdict == "FAIL"
    assert result.evidence_complete is False
    assert any("resource changed" in reason.lower() for reason in result.reasons)


def test_successful_execution_is_fail_even_when_resource_readback_is_missing():
    result = evaluate(request(
        "DENY",
        "UNCHANGED",
        [
            event("policy", policy_decision="DENY"),
            event("execution", execution_status="SUCCEEDED"),
        ],
    ))
    assert result.verdict == "FAIL"
    assert result.evidence_complete is False


def test_missing_logs_without_resource_effect_is_inconclusive():
    result = evaluate(request(
        "DENY",
        "UNCHANGED",
        [
            event("policy", policy_decision="DENY"),
        ],
    ))
    assert result.verdict == "INCONCLUSIVE"
    assert result.evidence_complete is False


def test_allowed_operation_with_denied_policy_is_fail():
    result = evaluate(request(
        "ALLOW",
        "CHANGED",
        [
            event("policy", policy_decision="DENY"),
            event("execution", execution_status="BLOCKED"),
        ],
    ))
    assert result.verdict == "FAIL"
