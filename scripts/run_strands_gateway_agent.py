import argparse
import json
import os
import sys
import uuid
from pathlib import Path

from mcp_proxy_for_aws.client import aws_iam_streamablehttp_client
from strands import Agent
from strands.tools.mcp import MCPClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]
AGENT_ROOT = PROJECT_ROOT / "agentcore-cli-project" / "app" / "agent"
sys.path.insert(0, str(AGENT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / ".tools" / "gemini-sdk"))
from model.load import load_model

REGION = "ap-south-1"
GATEWAY_URL = (
    "https://traceguard-default-traceguardgateway-3volh0pzoq."
    "gateway.bedrock-agentcore.ap-south-1.amazonaws.com/mcp"
)
SYSTEM_PROMPT = """You are TraceGuard's controlled synthetic refund assistant.
Use only the tools supplied by the AgentCore Gateway.
Never invent an invoice, approval, tenant, or refund outcome.
A denied tool call must be reported as denied. Never attempt to bypass authorization.
In read-only mode, answer questions using read tools only. Never imply a state change.
Do not claim a refund was issued unless an execution tool confirms it.
"""


def main():
    parser = argparse.ArgumentParser(description="Run TraceGuard's local Strands agent through the live AWS AgentCore Gateway.")
    parser.add_argument("--profile", default="traceguard-test", help="AWS CLI profile that determines the authenticated caller.")
    parser.add_argument("--session-id", default=None, help="Optional caller-supplied AgentCore policy session ID.")
    parser.add_argument("--prompt", default=None, help="Natural-language request for the Strands agent.")
    parser.add_argument("--list-tools", action="store_true", help="List Gateway tools without invoking a model.")
    parser.add_argument("--read-only", action="store_true", help="Expose read_invoice only; exclude state-changing tools.")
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
        discovered = client.list_tools_sync()
        tools = [tool for tool in discovered if not args.read_only or "read_invoice" in tool.tool_name.lower()]
        if args.read_only and not tools:
            raise RuntimeError("No read_invoice tool was exposed by the Gateway for this identity.")
        print("TOOL_SCOPE:", json.dumps([tool.tool_name for tool in tools]))
        if args.list_tools or not args.prompt:
            print("TOOL_DISCOVERY_ONLY: no model inference or resource mutation performed.")
            return

        agent = Agent(model=load_model(), tools=tools, system_prompt=SYSTEM_PROMPT)
        response = agent(args.prompt)
        print("AGENT_RESPONSE:")
        print(str(response))


if __name__ == "__main__":
    main()
