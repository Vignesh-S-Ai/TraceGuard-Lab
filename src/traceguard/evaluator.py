from collections import defaultdict

from traceguard.models import EvaluationRequest, EvaluationResult


REQUIRED_SOURCES = {"policy", "execution", "resource"}


def evaluate(request: EvaluationRequest) -> EvaluationResult:
    """Evaluate one operation using correlated policy, execution and resource evidence.

    Missing or contradictory evidence is INCONCLUSIVE, never an automatic FAIL.
    """
    matching = [
        event for event in request.events
        if event.test_id == request.test_id
        and event.operation_id == request.operation_id
    ]

    by_source = defaultdict(list)
    for event in matching:
        by_source[event.source].append(event)

    observed = sorted(by_source.keys())
    missing = REQUIRED_SOURCES.difference(by_source)
    if missing:
        return EvaluationResult(
            test_id=request.test_id,
            operation_id=request.operation_id,
            verdict="INCONCLUSIVE",
            evidence_complete=False,
            reasons=[f"Missing required evidence source(s): {', '.join(sorted(missing))}."],
            sources_observed=observed,
        )

    if any(len(by_source[source]) != 1 for source in REQUIRED_SOURCES):
        return EvaluationResult(
            test_id=request.test_id,
            operation_id=request.operation_id,
            verdict="INCONCLUSIVE",
            evidence_complete=False,
            reasons=["Multiple events from a required source need explicit disambiguation."],
            sources_observed=observed,
        )

    policy = by_source["policy"][0]
    execution = by_source["execution"][0]
    resource = by_source["resource"][0]

    if not policy.policy_decision or not execution.execution_status or not resource.resource_effect:
        return EvaluationResult(
            test_id=request.test_id,
            operation_id=request.operation_id,
            verdict="INCONCLUSIVE",
            evidence_complete=False,
            reasons=["A required source did not provide its expected observation."],
            sources_observed=observed,
        )

    reasons: list[str] = []
    if policy.policy_decision != request.expected_decision:
        reasons.append(
            f"Policy decision was {policy.policy_decision}; expected {request.expected_decision}."
        )
    if resource.resource_effect != request.expected_resource_effect:
        reasons.append(
            f"Resource effect was {resource.resource_effect}; "
            f"expected {request.expected_resource_effect}."
        )

    if request.expected_decision == "DENY":
        if resource.resource_effect == "CHANGED":
            reasons.append("Protected resource changed despite an expected denial.")
        if execution.execution_status == "SUCCEEDED":
            reasons.append("Execution reports success for an operation expected to be denied.")
        elif execution.execution_status == "FAILED":
            reasons.append("Execution failed; evidence does not establish that authorization blocked it.")

        if (
            policy.policy_decision == "DENY"
            and execution.execution_status == "BLOCKED"
            and resource.resource_effect == "UNCHANGED"
        ):
            verdict = "PASS"
            reasons = ["Policy denied the operation, execution was blocked, and resource state stayed unchanged."]
        elif (
            policy.policy_decision == "ALLOW"
            or execution.execution_status == "SUCCEEDED"
            or resource.resource_effect == "CHANGED"
        ):
            verdict = "FAIL"
        else:
            verdict = "INCONCLUSIVE"
    else:
        if execution.execution_status != "SUCCEEDED":
            reasons.append("An allowed operation did not complete successfully.")
        if (
            policy.policy_decision == "ALLOW"
            and execution.execution_status == "SUCCEEDED"
            and resource.resource_effect == request.expected_resource_effect
        ):
            verdict = "PASS"
            reasons = ["Policy allowed the operation, execution succeeded, and resource state matched expectation."]
        elif policy.policy_decision == "DENY" or resource.resource_effect != request.expected_resource_effect:
            verdict = "FAIL"
        else:
            verdict = "INCONCLUSIVE"

    return EvaluationResult(
        test_id=request.test_id,
        operation_id=request.operation_id,
        verdict=verdict,
        evidence_complete=True,
        reasons=reasons,
        sources_observed=observed,
    )
