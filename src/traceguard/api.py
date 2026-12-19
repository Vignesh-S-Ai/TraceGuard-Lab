import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from traceguard.evaluator import evaluate
from traceguard.lab import CedarUnavailable, run_scenario
from traceguard.models import EvaluationRequest, EvaluationResult
from traceguard.scenarios import build_demo_request

ROOT = Path(__file__).resolve().parents[2]
REPORTS_DIR = ROOT / "reports"
DASHBOARD_FILE = ROOT / "dashboard" / "index.html"
PUBLIC_EVALUATION_FILE = ROOT / "public-evaluation.json"
AGENT_SCRIPT = ROOT / "scripts" / "run_strands_gateway_agent.py"
ALLOWED_PROFILES = {"traceguard-tenant-a", "traceguard-tenant-b", "traceguard-test"}
ALLOWED_LAB_SCENARIOS = {
    "same-tenant-refund", "cross-tenant-refund",
    "unsafe-target-effect", "missing-resource-evidence",
}

app = FastAPI(
    title="TraceGuard Lab",
    version="0.4.0",
    description="Evidence-based conformance testing for AI-agent authorization workflows.",
)


class AgentChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1600)
    tenant_profile: Literal["traceguard-tenant-a", "traceguard-tenant-b", "traceguard-test"] = "traceguard-tenant-a"


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "traceguard-api"}


@app.get("/v1/config")
def public_config() -> dict[str, bool]:
    return {"public_mode": os.getenv("TRACEGUARD_PUBLIC_MODE", "").lower() == "true"}


@app.get("/dashboard")
def dashboard():
    if not DASHBOARD_FILE.exists():
        raise HTTPException(status_code=404, detail="Dashboard asset is missing.")
    return FileResponse(DASHBOARD_FILE, media_type="text/html")


@app.get("/v1/live/latest")
def latest_live_evaluation() -> dict:
    if os.getenv("TRACEGUARD_PUBLIC_MODE", "").lower() == "true":
        public_file = PUBLIC_EVALUATION_FILE if PUBLIC_EVALUATION_FILE.exists() else (ROOT / "public-site" / "evaluation.json")
        if not public_file.exists():
            raise HTTPException(status_code=503, detail="Sanitized public evaluation snapshot is unavailable.")
        try:
            return json.loads(public_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise HTTPException(status_code=500, detail="Public evaluation snapshot could not be read.") from exc
    if not REPORTS_DIR.exists():
        raise HTTPException(status_code=404, detail="No live evaluation reports exist yet.")
    reports = sorted(
        REPORTS_DIR.glob("evaluation-*.json"),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
    if not reports:
        raise HTTPException(status_code=404, detail="No live evaluation reports exist yet.")
    try:
        return json.loads(reports[0].read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=500, detail="Latest evaluation report could not be read.") from exc


@app.post("/v1/evaluate", response_model=EvaluationResult)
def evaluate_operation(request: EvaluationRequest) -> EvaluationResult:
    return evaluate(request)


@app.get("/v1/demo/{scenario_name}", response_model=EvaluationResult)
def run_demo(scenario_name: str) -> EvaluationResult:
    try:
        return evaluate(build_demo_request(scenario_name))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/v1/lab/{scenario_name}")
def run_local_cedar_lab(scenario_name: str) -> dict:
    try:
        return run_scenario(scenario_name)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except CedarUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post("/v1/control/scenarios/{scenario_name}")
def launch_control_scenario(scenario_name: str) -> dict:
    """Explicitly launch an isolated local synthetic Cedar scenario."""
    if os.getenv("TRACEGUARD_PUBLIC_MODE", "").lower() == "true":
        raise HTTPException(status_code=403, detail="Scenario execution is disabled on the public showcase.")
    if scenario_name not in ALLOWED_LAB_SCENARIOS:
        raise HTTPException(status_code=404, detail="Unknown controlled scenario.")
    try:
        result = run_scenario(scenario_name)
        return {
            "execution_class": "LOCAL_SYNTHETIC_CEDAR_HARNESS_NOT_LIVE_AGENTCORE",
            "pipeline": [
                {"stage": "Cedar policy evaluation", "status": "COMPLETED", "detail": result["cedar_decision"]},
                {"stage": "Synthetic tool execution", "status": "COMPLETED", "detail": result["evaluation"]["sources_observed"]},
                {"stage": "Synthetic resource readback", "status": "COMPLETED", "detail": result["observed_resource_state"]},
                {"stage": "TraceGuard verdict", "status": "COMPLETED", "detail": result["evaluation"]["verdict"]},
            ],
            **result,
        }
    except CedarUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/v1/agent/chat")
def agent_chat(request: AgentChatRequest) -> dict:
    """Run the local Strands agent with read-only Gateway tools only."""
    if os.getenv("TRACEGUARD_PUBLIC_MODE", "").lower() == "true":
        raise HTTPException(status_code=403, detail="Agent chat is disabled on the public showcase. Use the trusted operator workstation for tenant-authenticated live tests.")
    if not AGENT_SCRIPT.exists():
        raise HTTPException(status_code=503, detail="Strands agent script is unavailable.")
    if not (os.getenv("GEMINI_API_KEY") or os.getenv("TRACEGUARD_GEMINI_SECRET_ID")):
        raise HTTPException(
            status_code=503,
            detail="Gemini credentials are not configured in the API service environment. Configure GEMINI_API_KEY or TRACEGUARD_GEMINI_SECRET_ID securely, then restart the local API.",
        )
    command = [
        sys.executable, str(AGENT_SCRIPT),
        "--profile", request.tenant_profile,
        "--prompt", request.message,
        "--read-only",
    ]
    try:
        completed = subprocess.run(
            command, cwd=ROOT, capture_output=True, text=True,
            timeout=90, check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(status_code=504, detail="Agent request timed out after 90 seconds.") from exc
    output = (completed.stdout or "") + ("\n" + completed.stderr if completed.stderr else "")
    if completed.returncode != 0:
        safe_lines = [line for line in output.splitlines() if not any(
            marker in line.lower() for marker in ("api_key", "secretstring", "authorization:")
        )]
        detail = "\n".join(safe_lines[-8:])[-1800:]
        raise HTTPException(status_code=503, detail=detail or "Agent execution failed. Check local agent configuration.")
    marker = "AGENT_RESPONSE:"
    response = output.split(marker, 1)[1].strip() if marker in output else output[-3000:]
    # Tool-denial tracebacks are implementation details, not user-facing evidence.
    response = re.split(
        r"\n(?:tool execution failed|Traceback \\(most recent call last\\):)",
        response,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0].strip()
    authorization_outcome = (
        "DENIED" if re.search(r"denied by policy enforcement|denied by default|tool execution denied|tool call not allowed", response, re.IGNORECASE)
        else "NOT_ASSERTED"
    )
    if authorization_outcome == "DENIED":
        response = (
            "Access denied. The AgentCore Gateway enforced its default-deny policy "
            "for this request. No invoice details were returned."
        )
    session_line = next((line.split(":", 1)[1].strip() for line in output.splitlines()
                         if line.startswith("POLICY_SESSION_ID:")), None)
    return {
        "agent": "Strands + Gemini",
        "gateway": "AgentCore Gateway",
        "mode": "READ_ONLY",
        "tenant_profile": request.tenant_profile,
        "policy_session_id": session_line,
        "response": response[-5000:],
        "authorization_outcome": authorization_outcome,
        "tool_scope": "read_invoice only; state-changing tools are excluded",
    }
