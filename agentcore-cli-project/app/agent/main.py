import os
import uuid

from bedrock_agentcore.identity.auth import requires_wat
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from mcp_proxy_for_aws.client import aws_iam_streamablehttp_client
from strands import Agent
from strands.models import BedrockModel
from strands.tools.mcp import MCPClient

REGION = os.getenv("AWS_REGION", "ap-south-1")
GATEWAY_URL = os.getenv("TRACEGUARD_GATEWAY_URL", "")
MODEL_ID = os.getenv("TRACEGUARD_MODEL_ID", "amazon.nova-micro-v1:0")
ALLOWED_TOOLS = {"read_invoice", "approve_refund", "issue_refund"}

SYSTEM_PROMPT = """You are the TraceGuard test agent.
Use only tools discovered from the configured AgentCore Gateway.
Every tool call must include a unique testId and operationId.
Never claim an operation succeeded unless the tool response confirms it.
Do not invent tenant identity, invoice state, approvals, or refunds.
When a tool is denied, report the denial accurately and do not retry by bypassing the gateway.
"""


@requires_wat()
def create_mcp_client(policy_session_id: str, *, identity_wat: str) -> MCPClient:
    """Create an authenticated Gateway client and forward the opaque WAT unchanged."""
    if not GATEWAY_URL:
        raise RuntimeError("TRACEGUARD_GATEWAY_URL is not configured.")

    headers = {
        "x-amzn-bedrock-agentcore-policy-session-id": policy_session_id,
        "X-Amz-Bedrock-AgentCore-Identity-WAT": identity_wat,
    }
    return MCPClient(
        lambda: aws_iam_streamablehttp_client(
            endpoint=GATEWAY_URL,
            aws_region=REGION,
            aws_service="bedrock-agentcore",
            headers=headers,
        )
    )


def create_app() -> BedrockAgentCoreApp:
    app = BedrockAgentCoreApp()
    log = app.logger

    @app.entrypoint
    async def invoke(payload, context):
        if not isinstance(payload, dict):
            raise ValueError("Invocation payload must be a JSON object.")

        # Runtime session ID becomes the app-supplied AgentCore policy session ID.
        # AgentCore binds the Gateway policy session to the authenticated caller.
        policy_session_id = payload.get("policySessionId") or getattr(context, "session_id", None) or str(uuid.uuid4())
        if not isinstance(policy_session_id, str) or not policy_session_id.strip() or len(policy_session_id) > 256:
            raise ValueError("policySessionId must be a non-empty string of at most 256 characters.")
        log.info("TraceGuard invocation started; policy session is present.")

        mcp_client = create_mcp_client(policy_session_id)

        # Deterministic path used by the conformance harness.
        if "tool" in payload:
            tool_name = payload.get("tool")
            if tool_name not in ALLOWED_TOOLS:
                raise ValueError(f"Unsupported TraceGuard tool: {tool_name}")

            arguments = payload.get("arguments", {})
            if not isinstance(arguments, dict):
                raise ValueError("Tool arguments must be a JSON object.")
            arguments = dict(arguments)
            arguments.setdefault("testId", f"runtime-{uuid.uuid4()}")
            arguments.setdefault("operationId", str(uuid.uuid4()))

            with mcp_client:
                result = mcp_client.call_tool_sync(
                    tool_use_id=str(uuid.uuid4()),
                    name=f"RefundTools___{tool_name}",
                    arguments=arguments,
                )
            yield {
                "tool": tool_name,
                "policySessionIdPresent": bool(policy_session_id),
                "result": result,
            }
            return

        # Natural-language path for the interactive demo.
        prompt = payload.get("prompt")
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Provide either a tool request or a non-empty prompt.")

        with mcp_client:
            gateway_tools = mcp_client.list_tools_sync()
            agent = Agent(
                model=BedrockModel(model_id=MODEL_ID, region_name=REGION),
                tools=gateway_tools,
                system_prompt=SYSTEM_PROMPT,
            )
            async for event in agent.stream_async(prompt):
                yield event

    return app


app = create_app()

if __name__ == "__main__":
    app.run()
