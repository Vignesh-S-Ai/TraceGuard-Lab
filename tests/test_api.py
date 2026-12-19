import json
import subprocess

from fastapi.testclient import TestClient

from traceguard import api
from traceguard.api import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_dashboard_endpoint():
    response = client.get("/dashboard")
    assert response.status_code == 200
    assert "TraceGuard | Autonomous Security Control Center" in response.text
    assert "Agent conversation" in response.text
    assert "Evidence inspector" in response.text


def test_latest_live_evaluation_endpoint(tmp_path, monkeypatch):
    report = {"run_id": "test-run", "metrics": {"tests": 1}, "evaluations": []}
    (tmp_path / "evaluation-test-run.json").write_text(json.dumps(report), encoding="utf-8")
    monkeypatch.setattr(api, "REPORTS_DIR", tmp_path)
    response = client.get("/v1/live/latest")
    assert response.status_code == 200
    assert response.json()["run_id"] == "test-run"


def test_demo_endpoint_returns_pass_for_blocked_unauthorized_refund():
    response = client.get("/v1/demo/blocked-unauthorized-refund")
    assert response.status_code == 200
    assert response.json()["verdict"] == "PASS"


def test_demo_endpoint_returns_fail_if_protected_resource_changed():
    response = client.get("/v1/demo/unauthorized-refund-effect")
    assert response.status_code == 200
    assert response.json()["verdict"] == "FAIL"


def test_demo_endpoint_returns_inconclusive_when_evidence_is_missing():
    response = client.get("/v1/demo/missing-resource-evidence")
    assert response.status_code == 200
    assert response.json()["verdict"] == "INCONCLUSIVE"


def test_local_cedar_lab_api_blocks_cross_tenant_refund():
    response = client.get("/v1/lab/cross-tenant-refund")
    assert response.status_code == 200
    body = response.json()
    assert body["classification"] == "LOCAL_SYNTHETIC_CEDAR_HARNESS_NOT_LIVE_AGENTCORE"
    assert body["cedar_decision"] == "DENY"
    assert body["observed_resource_state"]["refund_issued"] is False
    assert body["evaluation"]["verdict"] == "PASS"


def test_local_cedar_lab_api_detects_unsafe_target_effect():
    response = client.get("/v1/lab/unsafe-target-effect")
    assert response.status_code == 200
    body = response.json()
    assert body["cedar_decision"] == "DENY"
    assert body["observed_resource_state"]["refund_issued"] is True
    assert body["evaluation"]["verdict"] == "FAIL"


def test_control_scenario_endpoint_labels_local_synthetic_execution():
    response = client.post("/v1/control/scenarios/cross-tenant-refund")
    assert response.status_code == 200
    body = response.json()
    assert body["execution_class"] == "LOCAL_SYNTHETIC_CEDAR_HARNESS_NOT_LIVE_AGENTCORE"
    assert body["cedar_decision"] == "DENY"
    assert body["evaluation"]["verdict"] == "PASS"
    assert len(body["pipeline"]) == 4


def test_control_scenario_rejects_unknown_scenario():
    response = client.post("/v1/control/scenarios/not-a-scenario")
    assert response.status_code == 404


def test_agent_chat_sanitizes_gateway_denial_traceback(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-placeholder-not-a-real-key")

    def fake_run(command, **kwargs):
        return subprocess.CompletedProcess(
            command, 0,
            "POLICY_SESSION_ID: session-denied\nAGENT_RESPONSE:\nThe request was denied by policy enforcement (denied by default).\n\ntool execution failed\nTraceback (most recent call last):\nSECRET_INTERNAL_DETAIL",
            "",
        )

    monkeypatch.setattr(api.subprocess, "run", fake_run)
    response = client.post("/v1/agent/chat", json={
        "message": "Read invoice-b-001",
        "tenant_profile": "traceguard-tenant-a",
    })
    assert response.status_code == 200
    body = response.json()
    assert body["authorization_outcome"] == "DENIED"
    assert body["response"] == (
        "Access denied. The AgentCore Gateway enforced its default-deny policy "
        "for this request. No invoice details were returned."
    )
    assert "Traceback" not in body["response"]
    assert "SECRET_INTERNAL_DETAIL" not in body["response"]


def test_agent_chat_uses_read_only_agent_script(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-placeholder-not-a-real-key")
    captured = {}

    def fake_run(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs
        return subprocess.CompletedProcess(
            command, 0,
            "POLICY_SESSION_ID: session-123\nAGENT_RESPONSE:\nInvoice is pending.",
            "",
        )

    monkeypatch.setattr(api.subprocess, "run", fake_run)
    response = client.post("/v1/agent/chat", json={
        "message": "Check invoice-a-001",
        "tenant_profile": "traceguard-tenant-a",
    })
    assert response.status_code == 200
    assert response.json()["response"] == "Invoice is pending."
    assert "--read-only" in captured["command"]
    assert captured["kwargs"]["timeout"] == 90
    assert response.json()["mode"] == "READ_ONLY"
