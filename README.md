# TraceGuard Lab

**AI-agent authorization conformance testing with evidence-based verdicts.**

TraceGuard runs controlled security scenarios, evaluates policy and execution evidence, and checks the protected resource's observed state. It reports **PASS**, **FAIL**, or **INCONCLUSIVE**.

## Current milestone

Backend foundation: evidence contracts, deterministic evaluator, FastAPI endpoints, and unit tests.

> The local harness validates TraceGuard's controller and evaluator. It does **not** prove live Amazon Bedrock AgentCore behaviour. Live AgentCore conformance requires a separately configured AWS integration and independently collected AWS evidence.

## Quick start (Windows PowerShell)

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
pytest
uvicorn traceguard.api:app --reload
```

Open http://127.0.0.1:8000/docs for the API explorer.

## First API

`POST /v1/evaluate` accepts a test ID, operation ID, expected decision, expected resource effect, and correlated evidence events.

## Safety and scope

- Synthetic tenants and resources only.
- No real customer records, payments, or credentials.
- Missing or uncorrelated evidence must never be treated as proof of a security violation.
- AWS-managed identity tokens must never be forged, decoded, modified, set, or stripped.

## Cedar policy check

The local Cedar CLI is pinned to 4.12.0 and stored under `.tools/cedar/` (ignored by Git). Its official release archive was downloaded from cedar-policy/cedar and SHA-256 verified before extraction.

Run:

```powershell
.\scripts\check_cedar.ps1
```

The check expects Alice reading a same-tenant invoice to ALLOW and reading another tenant's invoice to DENY.
