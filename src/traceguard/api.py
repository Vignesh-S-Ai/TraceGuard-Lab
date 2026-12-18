import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from traceguard.evaluator import evaluate
from traceguard.lab import CedarUnavailable, run_scenario
from traceguard.models import EvaluationRequest, EvaluationResult
from traceguard.scenarios import build_demo_request

ROOT = Path(__file__).resolve().parents[2]
REPORTS_DIR = ROOT / "reports"
DASHBOARD_FILE = ROOT / "dashboard" / "index.html"

app = FastAPI(
    title="TraceGuard Lab",
    version="0.3.0",
    description="Evidence-based conformance testing for AI-agent authorization workflows.",
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "traceguard-api"}


@app.get("/dashboard")
def dashboard():
    if not DASHBOARD_FILE.exists():
        raise HTTPException(status_code=404, detail="Dashboard asset is missing.")
    return FileResponse(DASHBOARD_FILE, media_type="text/html")


@app.get("/v1/live/latest")
def latest_live_evaluation() -> dict:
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
