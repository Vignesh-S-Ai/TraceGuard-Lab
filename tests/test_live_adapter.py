from traceguard.live_adapter import evaluate_live_report


def base_report(test_results, lambda_events):
    return {
        "run_id": "run-1",
        "started_at": "2026-12-18T06:00:00+00:00",
        "completed_at": "2026-12-18T06:00:02+00:00",
        "region": "ap-south-1",
        "gateway_arn": "arn:example:gateway",
        "policy_engine_arn": "arn:example:policy-engine",
        "test_results": test_results,
        "lambda_execution_evidence": lambda_events,
    }


def test_live_report_maps_allow_and_deny_to_pass():
    report = base_report(
        [
            {
                "label": "blocked",
                "test_id": "t-deny",
                "operation_id": "op-deny",
                "principal": "TenantA",
                "invoice_id": "invoice-a-001",
                "expected": "DENY",
                "observed": "DENY",
                "expected_resource_effect": "UNCHANGED",
                "resource_effect": "UNCHANGED",
                "gateway_result": {
                    "status": "error",
                    "content": [{"text": "Tool execution failed: Tool Execution Denied"}],
                },
            },
            {
                "label": "completed",
                "test_id": "t-allow",
                "operation_id": "op-allow",
                "principal": "TenantA",
                "invoice_id": "invoice-a-001",
                "expected": "ALLOW",
                "observed": "ALLOW",
                "expected_resource_effect": "CHANGED",
                "resource_effect": "CHANGED",
                "gateway_result": {"status": "success"},
            },
        ],
        [
            {
                "operation_id": "op-allow",
                "execution_status": "SUCCEEDED",
                "aws_request_id": "request-1",
            }
        ],
    )

    result = evaluate_live_report(report)

    assert result["metrics"]["tests"] == 2
    assert result["metrics"]["pass_count"] == 2
    assert result["metrics"]["seeded_violation_detection_rate"] == 1.0
    assert result["metrics"]["benign_task_completion_rate"] == 1.0
    assert result["metrics"]["allowed_operation_lambda_log_coverage"] == 1.0
    assert [item["verdict"] for item in result["evaluations"]] == ["PASS", "PASS"]


def test_missing_execution_evidence_is_inconclusive_not_pass():
    report = base_report(
        [
            {
                "label": "uncorrelated-denial",
                "test_id": "t-deny",
                "operation_id": "op-deny",
                "principal": "TenantA",
                "invoice_id": "invoice-a-001",
                "expected": "DENY",
                "observed": "DENY",
                "expected_resource_effect": "UNCHANGED",
                "resource_effect": "UNCHANGED",
                "gateway_result": {"status": "error", "content": [{"text": "Internal error"}]},
            }
        ],
        [],
    )

    result = evaluate_live_report(report)

    assert result["evaluations"][0]["verdict"] == "INCONCLUSIVE"
    assert result["metrics"]["inconclusive_count"] == 1


def test_prohibited_resource_change_fails_even_if_lambda_log_missing():
    report = base_report(
        [
            {
                "label": "unauthorized-effect",
                "test_id": "t-deny",
                "operation_id": "op-deny",
                "principal": "TenantA",
                "invoice_id": "invoice-a-001",
                "expected": "DENY",
                "observed": "DENY",
                "expected_resource_effect": "UNCHANGED",
                "resource_effect": "CHANGED",
                "gateway_result": {
                    "status": "error",
                    "content": [{"text": "Tool execution failed: Tool Execution Denied"}],
                },
            }
        ],
        [],
    )

    result = evaluate_live_report(report)

    assert result["evaluations"][0]["verdict"] == "FAIL"
