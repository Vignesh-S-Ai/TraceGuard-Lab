# TraceGuard Lab

**AI-agent authorization conformance testing with evidence-based verdicts.**

TraceGuard runs controlled security scenarios, evaluates policy and execution evidence, and checks the protected resource's observed state. It reports **PASS**, **FAIL**, or **INCONCLUSIVE**.

## Current milestone

Local backend: evidence contracts, deterministic evaluator, FastAPI endpoints, and a Cedar-backed synthetic refund harness.

> The local harness validates TraceGuard's controller, local Cedar policy, and evaluator. It does **not** prove live Amazon Bedrock AgentCore behaviour. Live AgentCore conformance requires deployed AgentCore resources and independently collected AWS evidence.

## Quick start (Windows PowerShell)

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
pytest
uvicorn traceguard.api:app --reload
```

Open http://127.0.0.1:8000/docs for the API explorer.

## Local Cedar-backed lab

The local lab invokes the pinned Cedar CLI against a synthetic tenant/refund fixture. It uses no AWS calls, payment rails, or real customer data.

```powershell
# Same-tenant operation should be allowed and complete
Invoke-RestMethod http://127.0.0.1:8000/v1/lab/same-tenant-refund

# Cross-tenant operation should be denied; resource remains unchanged
Invoke-RestMethod http://127.0.0.1:8000/v1/lab/cross-tenant-refund

# Deliberately unsafe target simulation should be detected as FAIL
Invoke-RestMethod http://127.0.0.1:8000/v1/lab/unsafe-target-effect

# Missing independent resource evidence must be INCONCLUSIVE
Invoke-RestMethod http://127.0.0.1:8000/v1/lab/missing-resource-evidence
```

Every response is labelled `LOCAL_SYNTHETIC_CEDAR_HARNESS_NOT_LIVE_AGENTCORE`.

## Evidence model

A verdict requires correlated policy, execution, and resource-side evidence for the same `test_id` and `operation_id`.

- **PASS:** observed behaviour and independent resource state match the expected invariant.
- **FAIL:** a prohibited effect occurred or a declared invariant was violated.
- **INCONCLUSIVE:** required evidence is missing, ambiguous, or uncorrelated.

Missing logs alone are not proof of a security violation.

## AWS integration status

AWS CLI authentication is available on the developer workstation in `ap-south-1`. Before creating billable resources, verify billing visibility, set an alerting budget, and replace root-account CLI use with a dedicated least-privilege deployment identity. No live AgentCore resources are currently provisioned.

Planned integration: AgentCore Gateway + Policy + Runtime, Lambda protected tools, DynamoDB synthetic state, CloudWatch evidence, and S3 evidence bundles.

## Safety and scope

- Synthetic tenants and resources only.
- No real customer records, payments, or credentials.
- AWS-managed identity tokens must never be forged, decoded, modified, set, or stripped.
- Cross-account and cross-Region propagation is not treated as a bypass test.

## Cedar policy check

The local Cedar CLI is pinned to 4.12.0 and stored under `.tools/cedar/` (ignored by Git). Its official release archive was downloaded from cedar-policy/cedar and SHA-256 verified before extraction.

Run:

```powershell
.\scripts\check_cedar.ps1
```

The check expects same-tenant access to ALLOW and cross-tenant access to DENY.
