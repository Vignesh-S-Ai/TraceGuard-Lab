import json
import uuid
from mcp_proxy_for_aws.client import aws_iam_streamablehttp_client
from strands.tools.mcp import MCPClient

client = MCPClient(
    lambda: aws_iam_streamablehttp_client(
        endpoint="https://traceguard-default-traceguardgateway-3volh0pzoq.gateway.bedrock-agentcore.ap-south-1.amazonaws.com/mcp",
        aws_region="ap-south-1",
        aws_service="bedrock-agentcore",
        aws_profile="traceguard-tenant-a",
    )
)
with client:
    tools = client.list_tools_sync()
    print("TOOLS:", [tool.tool_name for tool in tools])
    result = client.call_tool_sync(
        tool_use_id=str(uuid.uuid4()),
        name="RefundTools___read_invoice",
        arguments={"invoiceId": "invoice-a-001", "testId": "diag-tenant-a", "operationId": str(uuid.uuid4())},
    )
    if hasattr(result, "model_dump"):
        print(json.dumps(result.model_dump(), default=str))
    else:
        print(str(result))
    print("IS_ERROR:", getattr(result, "isError", getattr(result, "is_error", None)))
