from fastapi.testclient import TestClient

from traceguard.api import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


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
