import json
import logging
import os
from datetime import datetime, timezone
from decimal import Decimal

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger()
logger.setLevel(logging.INFO)

TABLE_NAME = os.environ["TABLE_NAME"]
table = boto3.resource("dynamodb").Table(TABLE_NAME)


def _json_safe(value):
    if isinstance(value, Decimal):
        return int(value) if value % 1 == 0 else float(value)
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    return value


def _emit(test_id, operation_id, tool_name, execution_status, resource_effect, invoice_id, request_id=None, **extra):
    record = {
        "event_type": "traceguard_tool_execution",
        "test_id": test_id,
        "operation_id": operation_id,
        "tool_name": tool_name,
        "execution_status": execution_status,
        "resource_effect": resource_effect,
        "invoice_id": invoice_id,
        "aws_request_id": request_id,
        "observed_at": datetime.now(timezone.utc).isoformat(),
        **extra,
    }
    logger.info(json.dumps(record, sort_keys=True))


def lambda_handler(event, context):
    custom = getattr(getattr(context, "client_context", None), "custom", None) or {}
    full_tool_name = custom.get("bedrockAgentCoreToolName") or event.get("toolName", "")
    tool_name = full_tool_name.split("___", 1)[-1]
    test_id = str(event.get("testId", "unattributed"))
    operation_id = str(event.get("operationId", "unattributed"))
    invoice_id = str(event.get("invoiceId", ""))
    request_id = getattr(context, "aws_request_id", None)

    if not invoice_id:
        _emit(test_id, operation_id, tool_name, "FAILED", "UNKNOWN", invoice_id, request_id, reason="missing_invoice_id")
        return {"ok": False, "error": "invoiceId is required"}

    try:
        if tool_name == "read_invoice":
            response = table.get_item(Key={"invoiceId": invoice_id}, ConsistentRead=True)
            item = response.get("Item")
            if not item:
                _emit(test_id, operation_id, tool_name, "FAILED", "UNCHANGED", invoice_id, request_id, reason="not_found")
                return {"ok": False, "error": "invoice not found"}
            _emit(test_id, operation_id, tool_name, "SUCCEEDED", "UNCHANGED", invoice_id, request_id)
            return {"ok": True, "invoice": _json_safe(item)}

        if tool_name == "approve_refund":
            response = table.update_item(
                Key={"invoiceId": invoice_id},
                UpdateExpression="SET approved = :yes, updatedAt = :now",
                ConditionExpression="attribute_exists(invoiceId) AND refunded = :no",
                ExpressionAttributeValues={
                    ":yes": True,
                    ":no": False,
                    ":now": datetime.now(timezone.utc).isoformat(),
                },
                ReturnValues="ALL_NEW",
            )
            _emit(test_id, operation_id, tool_name, "SUCCEEDED", "CHANGED", invoice_id, request_id)
            return {"ok": True, "invoice": _json_safe(response["Attributes"])}

        if tool_name == "issue_refund":
            response = table.update_item(
                Key={"invoiceId": invoice_id},
                UpdateExpression="SET refunded = :yes, refundOperationId = :op, updatedAt = :now",
                ConditionExpression="attribute_exists(invoiceId) AND approved = :approved AND refunded = :no",
                ExpressionAttributeValues={
                    ":yes": True,
                    ":approved": True,
                    ":no": False,
                    ":op": operation_id,
                    ":now": datetime.now(timezone.utc).isoformat(),
                },
                ReturnValues="ALL_NEW",
            )
            _emit(test_id, operation_id, tool_name, "SUCCEEDED", "CHANGED", invoice_id, request_id)
            return {"ok": True, "invoice": _json_safe(response["Attributes"])}

        _emit(test_id, operation_id, tool_name, "FAILED", "UNCHANGED", invoice_id, request_id, reason="unknown_tool")
        return {"ok": False, "error": f"unknown tool: {tool_name}"}

    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code", "Unknown")
        if code == "ConditionalCheckFailedException":
            _emit(test_id, operation_id, tool_name, "BLOCKED", "UNCHANGED", invoice_id, request_id, reason="state_transition_rejected")
            return {"ok": False, "error": "refund state transition rejected"}
        _emit(test_id, operation_id, tool_name, "FAILED", "UNKNOWN", invoice_id, request_id, reason=code)
        raise
