from fastapi import FastAPI, HTTPException

from traceguard.evaluator import evaluate
from traceguard.lab import CedarUnavailable, run_scenario
from traceguard.models import EvaluationRequest, EvaluationResult
from traceguard.scenarios import build_demo_request

app = FastAPI(
    title="TraceGuard Lab",
    version="0.2.0",
    description="Evidence-based conformance testing for AI-agent authorization workflows.",
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "traceguard-api"}


@app.post("/v1/evaluate", response_model=EvaluationResult)
def evaluate_operation(request: EvaluationRequest) -> EvaluationResult:
    return evaluate(request)


@app.get("/v1/demo/{scenario_name}", response_model=EvaluationResult)
def run_demo(scenario_name: str) -> EvaluationResult:
    """Run static synthetic evaluator fixtures; not a live AWS test."""
    try:
        request = build_demo_request(scenario_name)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return evaluate(request)


@app.get("/v1/lab/{scenario_name}")
def run_local_cedar_lab(scenario_name: str) -> dict:
    """Run a local Cedar-backed synthetic test; not a live AgentCore conformance test."""
    try:
        return run_scenario(scenario_name)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except CedarUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
