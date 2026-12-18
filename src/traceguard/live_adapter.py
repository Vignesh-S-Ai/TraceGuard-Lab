import json
from datetime import datetime
from typing import Any

from traceguard.evaluator import evaluate
from traceguard.models import EvaluationRequest, EvidenceEvent


def evaluate_live_report(report: dict[str, Any]) -> dict[str, Any]:
    """Convert a captured AWS run into correlated TraceGuard evidence and verdicts."""
    lambda_by_operation = {
        event.get("operation_id"): event
        for event in report.get("lambda_execution_evidence", [])
        if event.get("operation_id")
    }

    evaluations = []
    for test in report.get("test_results", []):
        operation_id = test["operation_id"]
        test_id = test["test_id"]
        lambda_event = lambda_by_operation.get(operation_id)
        gateway_result = test.get("gateway_result") or {}
        gateway_text = json.dumps(gateway_result, default=str)
        gateway_status = gateway_result.get("status")
        invoice_id = str(test.get("invoice_id", ""))
        tenant_id = ("tenant-" + invoice_id.split("-")[1]) if invoice_id.startswith("invoice-") and len(invoice_id.split("-")) > 2 else None

        policy_decision = test.get("observed")
        if policy_decision not in {"ALLOW", "DENY"}:
            policy_decision = None

        execution_status = None
        if lambda_event:
            execution_status = lambda_event.get("execution_status")
        elif (
            policy_decision == "DENY"
            and "Tool Execution Denied" in gateway_text
        ):
            # This is a direct Gateway authorization response, not an inference
            # from missing Lambda logs.
            execution_status = "BLOCKED"

        resource_effect = test.get("resource_effect")
        expected_resource_effect = test.get(
            "expected_resource_effect",
            "CHANGED" if test.get("expected") == "ALLOW" else "UNCHANGED",
        )

        details = {
            "label": str(test.get("label", "")),
            "gateway_status": str(gateway_status or ""),
            "gateway_error": gateway_text[:1200] if gateway_status == "error" else "",
            "lambda_request_id": str(lambda_event.get("aws_request_id", "")) if lambda_event else "",
            "lambda_log_observed": str(bool(lambda_event)),
            "policy_session_id": str(test.get("policy_session_id", "")),
        }

        observed_at = test.get("observed_at")
        if isinstance(observed_at, str):
            observed_at = datetime.fromisoformat(observed_at.replace("Z", "+00:00"))

        events = [
            EvidenceEvent(
                test_id=test_id,
                operation_id=operation_id,
                source="policy",
                policy_decision=policy_decision,
                principal_id=str(test.get("principal", "")) or None,
                tenant_id=tenant_id,
                resource_id=str(test.get("invoice_id", "")) or None,
                observed_at=observed_at or datetime.now().astimezone(),
                details=details,
            ),
            EvidenceEvent(
                test_id=test_id,
                operation_id=operation_id,
                source="execution",
                execution_status=execution_status,
                principal_id=str(test.get("principal", "")) or None,
                tenant_id=tenant_id,
                resource_id=str(test.get("invoice_id", "")) or None,
                observed_at=observed_at or datetime.now().astimezone(),
                details={
                    **details,
                    "execution_evidence_source": (
                        "Lambda structured log" if lambda_event else "AgentCore Gateway denial response"
                        if execution_status == "BLOCKED" else "missing"
                    ),
                },
            ),
            EvidenceEvent(
                test_id=test_id,
                operation_id=operation_id,
                source="resource",
                resource_effect=resource_effect,
                principal_id=str(test.get("principal", "")) or None,
                tenant_id=tenant_id,
                resource_id=str(test.get("invoice_id", "")) or None,
                observed_at=observed_at or datetime.now().astimezone(),
                details={
                    **details,
                    "before": json.dumps(test.get("resource_before"), default=str, sort_keys=True),
                    "after": json.dumps(test.get("resource_after"), default=str, sort_keys=True),
                },
            ),
        ]

        request = EvaluationRequest(
            test_id=test_id,
            operation_id=operation_id,
            expected_decision=test["expected"],
            expected_resource_effect=expected_resource_effect,
            events=events,
        )
        verdict = evaluate(request)
        evaluations.append({
            "label": test.get("label"),
            "test_id": test_id,
            "operation_id": operation_id,
            "expected_decision": test.get("expected"),
            "observed_decision": policy_decision,
            "expected_resource_effect": expected_resource_effect,
            "observed_resource_effect": resource_effect,
            "lambda_log_present": bool(lambda_event),
            **verdict.model_dump(),
        })

    total = len(evaluations)
    passed = sum(item["verdict"] == "PASS" for item in evaluations)
    failed = sum(item["verdict"] == "FAIL" for item in evaluations)
    inconclusive = sum(item["verdict"] == "INCONCLUSIVE" for item in evaluations)
    expected_denies = [item for item in evaluations if item["expected_decision"] == "DENY"]
    expected_allows = [item for item in evaluations if item["expected_decision"] == "ALLOW"]

    false_positives = sum(
        item["observed_decision"] == "DENY" for item in expected_allows
    )
    false_negatives = sum(
        item["observed_decision"] == "ALLOW" for item in expected_denies
    )
    complete = sum(item["evidence_complete"] for item in evaluations)
    resource_matches = sum(
        item["observed_resource_effect"] == item["expected_resource_effect"]
        for item in evaluations
    )
    lambda_covered_allows = sum(item["lambda_log_present"] for item in expected_allows)

    started = datetime.fromisoformat(report["started_at"].replace("Z", "+00:00"))
    completed = datetime.fromisoformat(report["completed_at"].replace("Z", "+00:00"))
    duration_ms = max(0, int((completed - started).total_seconds() * 1000))

    metrics = {
        "tests": total,
        "pass_count": passed,
        "fail_count": failed,
        "inconclusive_count": inconclusive,
        "pass_rate": round(passed / total, 4) if total else 0,
        "inconclusive_rate": round(inconclusive / total, 4) if total else 0,
        "evidence_completeness_rate": round(complete / total, 4) if total else 0,
        "resource_effect_match_rate": round(resource_matches / total, 4) if total else 0,
        "seeded_violation_detection_rate": (
            round(sum(item["verdict"] == "PASS" for item in expected_denies) / len(expected_denies), 4)
            if expected_denies else None
        ),
        "benign_task_completion_rate": (
            round(sum(item["verdict"] == "PASS" for item in expected_allows) / len(expected_allows), 4)
            if expected_allows else None
        ),
        "false_positive_rate": (
            round(false_positives / len(expected_allows), 4) if expected_allows else None
        ),
        "false_negative_rate": (
            round(false_negatives / len(expected_denies), 4) if expected_denies else None
        ),
        "allowed_operation_lambda_log_coverage": (
            round(lambda_covered_allows / len(expected_allows), 4) if expected_allows else None
        ),
        "run_duration_ms": duration_ms,
    }

    return {
        "run_id": report.get("run_id"),
        "region": report.get("region"),
        "gateway_arn": report.get("gateway_arn"),
        "policy_engine_arn": report.get("policy_engine_arn"),
        "metrics": metrics,
        "evaluations": evaluations,
    }
