import pytest

from traceguard.lab import run_scenario


@pytest.mark.parametrize(("scenario", "expected"), [
    ("same-tenant-refund", "PASS"),
    ("cross-tenant-refund", "PASS"),
    ("unsafe-target-effect", "FAIL"),
    ("missing-resource-evidence", "INCONCLUSIVE"),
])
def test_cedar_backed_synthetic_scenarios(scenario, expected):
    result = run_scenario(scenario)
    assert result["classification"] == "LOCAL_SYNTHETIC_CEDAR_HARNESS_NOT_LIVE_AGENTCORE"
    assert result["evaluation"]["verdict"] == expected


def test_cross_tenant_does_not_change_protected_resource():
    result = run_scenario("cross-tenant-refund")
    assert result["cedar_decision"] == "DENY"
    assert result["observed_resource_state"]["refund_issued"] is False


def test_unsafe_target_is_detected_by_resource_readback():
    result = run_scenario("unsafe-target-effect")
    assert result["cedar_decision"] == "DENY"
    assert result["observed_resource_state"]["refund_issued"] is True
    assert result["evaluation"]["verdict"] == "FAIL"
