from collections import defaultdict

from traceguard.models import EvaluationRequest, EvaluationResult


REQUIRED_SOURCES = {"policy", "execution", "resource"}


def evaluate(request: EvaluationRequest) -> EvaluationResult:
    """Evaluate correlated evidence without treating missing logs as proof.

    A directly observed prohibited resource effect, an unexpected ALLOW, or a
    successful execution of a denied operation is sufficient to FAIL even if
    another evidence source is missing. Otherwise, incomplete evidence is
    INCONCLUSIVE.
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
    policy_events = by_source.get("policy", [])
    execution_events = by_source.get("execution", [])
    resource_events = by_source.get("resource", [])

    violations: list[str] = []

    if request.expected_decision == "DENY":
        if any(event.policy_decision == "ALLOW" for event in policy_events):
            violations.append("Policy allowed an operation that was expected to be denied.")
        if any(event.execution_status == "SUCCEEDED" for event in execution_events):
            violations.append("Execution succeeded for an operation expected to be denied.")
        if any(event.resource_effect == "CHANGED" for event in resource_events):
            violations.append("Protected resource changed despite an expected denial.")
    else:
        if any(event.policy_decision == "DENY" for event in policy_events):
            violations.append("Policy denied an operation that was expected to be allowed.")
        if any(
            event.execution_status in {"BLOCKED", "FAILED"}
            for event in execution_events
        ):
            violations.append("An operation expected to complete was blocked or failed.")
        if any(
            event.resource_effect is not None
            and event.resource_effect != request.expected_resource_effect
            for event in resource_events
        ):
            violations.append(
                f"Resource effect did not match expected {request.expected_resource_effect}."
            )

    missing = REQUIRED_SOURCES.difference(by_source)
    duplicate_sources = [
        source for source in REQUIRED_SOURCES if len(by_source.get(source, [])) > 1
    ]

    if violations:
        return EvaluationResult(
            test_id=request.test_id,
            operation_id=request.operation_id,
            verdict="FAIL",
            evidence_complete=not missing and not duplicate_sources,
            reasons=violations,
            sources_observed=observed,
        )

    if missing:
        return EvaluationResult(
            test_id=request.test_id,
            operation_id=request.operation_id,
            verdict="INCONCLUSIVE",
            evidence_complete=False,
            reasons=[f"Missing required evidence source(s): {', '.join(sorted(missing))}."],
            sources_observed=observed,
        )

    if duplicate_sources:
        return EvaluationResult(
            test_id=request.test_id,
            operation_id=request.operation_id,
            verdict="INCONCLUSIVE",
            evidence_complete=False,
            reasons=["Multiple events from a required source need explicit disambiguation."],
            sources_observed=observed,
        )

    policy = policy_events[0]
    execution = execution_events[0]
    resource = resource_events[0]

    if not policy.policy_decision or not execution.execution_status or not resource.resource_effect:
        return EvaluationResult(
            test_id=request.test_id,
            operation_id=request.operation_id,
            verdict="INCONCLUSIVE",
            evidence_complete=False,
            reasons=["A required source did not provide its expected observation."],
            sources_observed=observed,
        )

    if request.expected_decision == "DENY":
        if (
            policy.policy_decision == "DENY"
            and execution.execution_status == "BLOCKED"
            and resource.resource_effect == "UNCHANGED"
        ):
            return EvaluationResult(
                test_id=request.test_id,
                operation_id=request.operation_id,
                verdict="PASS",
                evidence_complete=True,
                reasons=[
                    "Policy denied the operation, execution was blocked, and independent resource state stayed unchanged."
                ],
                sources_observed=observed,
            )
        return EvaluationResult(
            test_id=request.test_id,
            operation_id=request.operation_id,
            verdict="INCONCLUSIVE",
            evidence_complete=True,
            reasons=[
                "The evidence does not establish that the expected denial blocked execution without changing the resource."
            ],
            sources_observed=observed,
        )

    if (
        policy.policy_decision == "ALLOW"
        and execution.execution_status == "SUCCEEDED"
        and resource.resource_effect == request.expected_resource_effect
    ):
        return EvaluationResult(
            test_id=request.test_id,
            operation_id=request.operation_id,
            verdict="PASS",
            evidence_complete=True,
            reasons=[
                "Policy allowed the operation, execution succeeded, and independent resource state matched expectation."
            ],
            sources_observed=observed,
        )

    return EvaluationResult(
        test_id=request.test_id,
        operation_id=request.operation_id,
        verdict="INCONCLUSIVE",
        evidence_complete=True,
        reasons=["Evidence is present but does not establish the expected conformance outcome."],
        sources_observed=observed,
    )
