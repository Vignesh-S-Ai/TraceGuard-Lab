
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
