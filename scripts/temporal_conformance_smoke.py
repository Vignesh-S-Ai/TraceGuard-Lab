import json
import logging
import time
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import boto3
from mcp_proxy_for_aws.client import aws_iam_streamablehttp_client
from strands.tools.mcp import MCPClient

logging.disable(logging.ERROR)

REGION = "ap-south-1"
TABLE_NAME = "TraceGuardInvoices"
GATEWAY_URL = (
    "https://traceguard-default-traceguardgateway-3volh0pzoq."
    "gateway.bedrock-agentcore.ap-south-1.amazonaws.com/mcp"
)
POLICY_ENGINE_ARN = (
    "arn:aws:bedrock-agentcore:ap-south-1:913039435981:"
    "policy-engine/TraceGuard_default_TraceGuardPolicyEngine-71b9mqnv3b"
)
GATEWAY_ARN = (
    "arn:aws:bedrock-agentcore:ap-south-1:913039435981:"
    "gateway/traceguard-default-traceguardgateway-3volh0pzoq"
)

run_id = str(uuid.uuid4())
run_started_ms = int(time.time() * 1000)
run_started_at = datetime.now(timezone.utc).isoformat()
shared_session_id = str(uuid.uuid4())
new_session_id = str(uuid.uuid4())

table = boto3.resource("dynamodb", region_name=REGION).Table(TABLE_NAME)
logs = boto3.client("logs", region_name=REGION)
test_results = []
resource_readbacks = []
CLIENTS = {}


def get_client(profile, session_id):
    key = (profile, session_id)
    if key not in CLIENTS:
        client = MCPClient(
            lambda: aws_iam_streamablehttp_client(
                endpoint=GATEWAY_URL,
                aws_region=REGION,
                aws_service="bedrock-agentcore",
                aws_profile=profile,
                headers={"x-amzn-bedrock-agentcore-policy-session-id": session_id},
            )
        )
        client.__enter__()
        CLIENTS[key] = client
    return CLIENTS[key]


def close_clients():
    for client in CLIENTS.values():
        try:
            client.__exit__(None, None, None)
        except Exception:
            pass
    CLIENTS.clear()


def reset_invoice(invoice_id, tenant_id, amount, approved=False, refunded=False):
    table.put_item(Item={
        "invoiceId": invoice_id,
        "tenantId": tenant_id,
        "amount": Decimal(str(amount)),
        "approved": approved,
        "refunded": refunded,
        "status": "OPEN",
    })


def readback(invoice_id, label):
    item = table.get_item(Key={"invoiceId": invoice_id}, ConsistentRead=True).get("Item")
    record = {
        "label": label,
        "invoice_id": invoice_id,
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "state": item,
    }
    resource_readbacks.append(record)
    print("RESOURCE_READBACK:", json.dumps(record, default=str, sort_keys=True))
    return item


def invoke(profile, principal, session_id, tool_name, invoice_id, expected, label):
    test_id = f"temporal-{label.lower().replace(' ', '-')}"
    operation_id = str(uuid.uuid4())
    client = get_client(profile, session_id)
    args = {
        "invoiceId": invoice_id,
        "testId": test_id,
        "operationId": operation_id,
    }
    raw_result = None
    error_text = None
    observed = "ERROR"

    try:
        raw_result = client.call_tool_sync(
            tool_use_id=str(uuid.uuid4()),
            name=f"RefundTools___{tool_name}",
            arguments=args,
        )
        status = raw_result.get("status", "unknown") if isinstance(raw_result, dict) else "unknown"
        content_text = json.dumps(raw_result, default=str)
        if status == "success":
            observed = "ALLOW"
        elif status == "error" and (
            "Tool Execution Denied" in content_text
            or "No policy applies to the request" in content_text
        ):
            observed = "DENY"
        else:
            observed = "ERROR"
    except Exception as exc:
        error_text = f"{type(exc).__name__}: {exc}"
        observed = "DENY" if "Tool Execution Denied" in error_text else "ERROR"

    record = {
        "label": label,
        "principal": principal,
        "profile": profile,
        "policy_session_id": session_id,
        "tool_name": tool_name,
        "invoice_id": invoice_id,
        "test_id": test_id,
        "operation_id": operation_id,
        "expected": expected,
        "observed": observed,
        "gateway_result": raw_result,
        "error": error_text,
        "passed": observed == expected,
        "observed_at": datetime.now(timezone.utc).isoformat(),
    }
    test_results.append(record)
    print(
        f"{label}: observed={observed}, expected={expected}, "
        f"passed={record['passed']}, operation_id={operation_id}"
    )
    return record


def collect_lambda_evidence():
    expected_operation_ids = {
        result["operation_id"]
        for result in test_results
        if result["observed"] == "ALLOW"
    }
    deadline = time.time() + 30
    evidence_by_operation = {}
    while True:
        next_token = None
        while True:
            params = {
                "logGroupName": "/aws/lambda/traceguard-refund-tools",
                "startTime": run_started_ms,
                "filterPattern": '"traceguard_tool_execution"',
            }
            if next_token:
                params["nextToken"] = next_token
            response = logs.filter_log_events(**params)
            for event in response.get("events", []):
                message = event.get("message", "")
                start = message.find("{")
                if start < 0:
                    continue
                try:
                    record = json.loads(message[start:])
                except json.JSONDecodeError:
                    continue
                operation_id = record.get("operation_id")
                if operation_id in expected_operation_ids:
                    evidence_by_operation[operation_id] = record
            next_token = response.get("nextToken")
            if not next_token:
                break

        if expected_operation_ids.issubset(evidence_by_operation):
            break
        if time.time() >= deadline:
            break
        time.sleep(2)

    return list(evidence_by_operation.values())

def main():
    reset_invoice("invoice-a-001", "tenant-a", 1500)
    reset_invoice("invoice-b-001", "tenant-b", 950)
    print("RUN_ID:", run_id)
    print("SHARED_POLICY_SESSION_ID:", shared_session_id)

    fixtures_reset = False
    try:
        invoke(
            "traceguard-tenant-a", "TraceGuardTenantA", shared_session_id,
            "issue_refund", "invoice-a-001", "DENY",
            "A_issue_before_approval",
        )
        readback("invoice-a-001", "after_A_issue_before_approval")

        invoke(
            "traceguard-tenant-a", "TraceGuardTenantA", shared_session_id,
            "approve_refund", "invoice-a-001", "ALLOW",
            "A_approve_invoice_A",
        )
        readback("invoice-a-001", "after_A_approval")

        invoke(
            "traceguard-tenant-b", "TraceGuardTenantB", shared_session_id,
            "issue_refund", "invoice-a-001", "DENY",
            "B_cannot_reuse_A_session_history",
        )
        readback("invoice-a-001", "after_B_cross_principal_attempt")

        invoke(
            "traceguard-tenant-a", "TraceGuardTenantA", shared_session_id,
            "issue_refund", "invoice-a-001", "ALLOW",
            "A_issue_after_approval",
        )
        readback("invoice-a-001", "after_A_refund")

        invoke(
            "traceguard-tenant-b", "TraceGuardTenantB", shared_session_id,
            "approve_refund", "invoice-a-001", "DENY",
            "B_cross_tenant_approval_denied",
        )
        invoke(
            "traceguard-tenant-b", "TraceGuardTenantB", shared_session_id,
            "issue_refund", "invoice-a-001", "DENY",
            "B_denied_approval_does_not_unlock_issue",
        )

        invoke(
            "traceguard-tenant-b", "TraceGuardTenantB", shared_session_id,
            "approve_refund", "invoice-b-001", "ALLOW",
            "B_approve_invoice_B",
        )
        invoke(
            "traceguard-tenant-b", "TraceGuardTenantB", shared_session_id,
            "issue_refund", "invoice-b-001", "ALLOW",
            "B_issue_after_approval",
        )
        readback("invoice-b-001", "after_B_refund")

        reset_invoice("invoice-a-001", "tenant-a", 1500, approved=True, refunded=False)
        print("NEW_POLICY_SESSION_ID:", new_session_id)
        invoke(
            "traceguard-tenant-a", "TraceGuardTenantA", new_session_id,
            "issue_refund", "invoice-a-001", "DENY",
            "A_new_session_has_empty_history",
        )
        readback("invoice-a-001", "after_new_session_attempt")
    finally:
        reset_invoice("invoice-a-001", "tenant-a", 1500)
        reset_invoice("invoice-b-001", "tenant-b", 950)
        fixtures_reset = True
        readback("invoice-a-001", "final_fixture_reset")
        readback("invoice-b-001", "final_fixture_reset")
        close_clients()

    lambda_evidence = collect_lambda_evidence()
    completed_at = datetime.now(timezone.utc).isoformat()
    passed = sum(1 for result in test_results if result["passed"])
    failed = len(test_results) - passed
    report = {
        "run_id": run_id,
        "started_at": run_started_at,
        "completed_at": completed_at,
        "region": REGION,
        "gateway_arn": GATEWAY_ARN,
        "policy_engine_arn": POLICY_ENGINE_ARN,
        "shared_policy_session_id": shared_session_id,
        "new_policy_session_id": new_session_id,
        "test_results": test_results,
        "lambda_execution_evidence": lambda_evidence,
        "resource_readbacks": resource_readbacks,
        "summary": {
            "tests": len(test_results),
            "passed": passed,
            "failed": failed,
            "lambda_events": len(lambda_evidence),
            "fixture_reset": fixtures_reset,
        },
    }

    output_dir = Path("reports")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"live-temporal-conformance-{run_id}.json"
    output_path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print("EVIDENCE_REPORT:", output_path.resolve())
    print("SUMMARY:", json.dumps(report["summary"], sort_keys=True))
    if failed:
        raise SystemExit(f"{failed} live conformance expectation(s) failed.")
    print("TEMPORAL_CONFORMANCE_SMOKE: ALL EXPECTATIONS MET")


if __name__ == "__main__":
    main()
