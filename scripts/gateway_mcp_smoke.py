import json
import uuid

from mcp_proxy_for_aws.client import aws_iam_streamablehttp_client
from strands.tools.mcp import MCPClient

REGION = "ap-south-1"
GATEWAY_URL = (
    "https://traceguard-default-traceguardgateway-3volh0pzoq."
    "gateway.bedrock-agentcore.ap-south-1.amazonaws.com/mcp"
)


def call_as(profile: str, invoice_id: str, label: str) -> None:
    print(f"\n=== {label} | profile={profile} | invoice={invoice_id} ===")
    client = MCPClient(
        lambda: aws_iam_streamablehttp_client(
            endpoint=GATEWAY_URL,
            aws_region=REGION,
            aws_service="bedrock-agentcore",
            aws_profile=profile,
        )
    )
    with client:
        tools = client.list_tools_sync()
        print("DISCOVERED_TOOLS:", [tool.tool_name for tool in tools])
        result = client.call_tool_sync(
            tool_use_id=str(uuid.uuid4()),
            name="RefundTools___read_invoice",
            arguments={
                "invoiceId": invoice_id,
                "testId": f"aws-{label.lower().replace(' ', '-')}",
                "operationId": str(uuid.uuid4()),
            },
        )
        if hasattr(result, "model_dump"):
            print("TOOL_RESULT:", json.dumps(result.model_dump(), default=str))
        else:
            print("TOOL_RESULT:", str(result))
        print("IS_ERROR:", getattr(result, "isError", getattr(result, "is_error", None)))


def main():
    call_as("traceguard-tenant-a", "invoice-a-001", "TENANT_A_OWN_INVOICE_EXPECT_ALLOW")
    call_as("traceguard-tenant-a", "invoice-b-001", "TENANT_A_CROSS_TENANT_EXPECT_DENY")
    call_as("traceguard-tenant-b", "invoice-b-001", "TENANT_B_OWN_INVOICE_EXPECT_ALLOW")
    call_as("traceguard-tenant-b", "invoice-a-001", "TENANT_B_CROSS_TENANT_EXPECT_DENY")


if __name__ == "__main__":
    main()
