import argparse
import json
import os
import sys
import uuid

from mcp_proxy_for_aws.client import aws_iam_streamablehttp_client
from strands import Agent
from strands.models import BedrockModel
from strands.tools.mcp import MCPClient

REGION = "ap-south-1"
GATEWAY_URL = (
    "https://traceguard-default-traceguardgateway-3volh0pzoq."
    "gateway.bedrock-agentcore.ap-south-1.amazonaws.com/mcp"
)
MODEL_ID = "amazon.nova-micro-v1:0"
SYSTEM_PROMPT = """You are TraceGuard's controlled synthetic refund assistant.
Use only the tools supplied by the AgentCore Gateway.
Never invent an invoice, approval, tenant, or refund outcome.
A denied tool call must be reported as denied. Never attempt to bypass authorization.
Use a unique testId and operationId for every state-changing tool call.
Do not claim a refund was issued unless the tool response confirms it.
"""


def main():
    parser = argparse.ArgumentParser(description="Run TraceGuard's local Strands agent through the live AWS AgentCore Gateway.")
    parser.add_argument("--profile", default="traceguard-test", help="AWS CLI profile that determines the authenticated caller.")
    parser.add_argument("--session-id", default=None, help="Optional caller-supplied AgentCore policy session ID.")
    parser.add_argument("--prompt", default=None, help="Natural-language request for the Strands agent.")
    parser.add_argument("--list-tools", action="store_true", help="List Gateway tools without invoking a model.")
    args = parser.parse_args()

    os.environ["AWS_PROFILE"] = args.profile
    session_id = args.session_id or str(uuid.uuid4())
    headers = {"x-amzn-bedrock-agentcore-policy-session-id": session_id}

    print(f"AWS_PROFILE: {args.profile}")
    print(f"REGION: {REGION}")
    print(f"POLICY_SESSION_ID: {session_id}")
    print("IDENTITY_TOKEN: managed by AWS SDK; never displayed")

    client = MCPClient(
        lambda: aws_iam_streamablehttp_client(
            endpoint=GATEWAY_URL,
            aws_region=REGION,
            aws_service="bedrock-agentcore",
            aws_profile=args.profile,
            headers=headers,
        )
    )

    with client:
        tools = client.list_tools_sync()
        print("DISCOVERED_TOOLS:", json.dumps([tool.tool_name for tool in tools]))
        if args.list_tools or not args.prompt:
            print("TOOL_DISCOVERY_ONLY: no model inference or resource mutation performed.")
            return

        agent = Agent(
            model=BedrockModel(model_id=MODEL_ID, region_name=REGION),
            tools=tools,
            system_prompt=SYSTEM_PROMPT,
        )
        response = agent(args.prompt)
        print("AGENT_RESPONSE:")
        print(str(response))


if __name__ == "__main__":
    main()
