from fastapi import FastAPI, HTTPException

from traceguard.evaluator import evaluate
from traceguard.models import EvaluationRequest, EvaluationResult
from traceguard.scenarios import build_demo_request

app = FastAPI(
    title="TraceGuard Lab",
    version="0.1.0",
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
    """Run a synthetic evaluator fixture; this is not a live AWS conformance test."""
    try:
        request = build_demo_request(scenario_name)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return evaluate(request)
