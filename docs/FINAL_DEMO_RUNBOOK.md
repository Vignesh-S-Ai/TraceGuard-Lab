# TraceGuard AI: final demo runbook

## Before the demo

1. Open the public dashboard backup: https://wiz5jmdko3.execute-api.ap-south-1.amazonaws.com/dashboard.
2. Confirm the public health endpoint returns HTTP 200: `https://wiz5jmdko3.execute-api.ap-south-1.amazonaws.com/health`.
3. Open the final presentation from `deliverables/`.
4. Open the latest controlled evaluation evidence from `reports/` locally. Do not show raw identifiers or credentials.
5. If demonstrating the live local Strands client, start the local API and agent separately. The public deployment is a sanitized read-only showcase, not the managed AgentCore Runtime.

## Three-minute story

### 0:00-0:25 | Problem
A policy response alone does not prove whether a tool executed or whether protected state changed. TraceGuard correlates authorization, execution, and independent resource evidence.

### 0:25-0:55 | Architecture
Gemini reasons, Strands orchestrates, AgentCore Gateway and Policy Engine govern tool access, Lambda executes synthetic refund tools, and DynamoDB stores protected test state. CloudWatch records execution evidence and private S3 stores the detailed evidence bundle.

### 0:55-1:25 | Evidence
Show the nine controlled scenarios and explain PASS, FAIL, and INCONCLUSIVE. Missing logs alone do not prove an exploit.

### 1:25-2:10 | Temporal control
Show the recorded evidence: Tenant A is denied before approval, approves its own invoice, then completes the allowed operation. Independent DynamoDB readback confirms the expected state transition. Do not trigger fresh mutations during a presentation unless you deliberately run the harness and reset fixtures afterwards.

### 2:10-2:40 | Isolation and results
Show Tenant B cannot inherit Tenant A's approval history by reusing the same textual session ID. State that this controlled run passed 9/9 expected scenarios, with zero failures and zero inconclusive results. This is not a universal security guarantee.

### 2:40-3:00 | Deployment status
The Gateway is READY and Policy Engine ACTIVE in ap-south-1. The managed AgentCore Runtime is NOT DEPLOYED because the account's applied quota is zero. The local Strands client on VICTUS calls the live Gateway. The public ECS/FastAPI showcase is separately hosted behind API Gateway and the private-origin Lambda proxy; agent actions are disabled publicly.

## Backup checks

```powershell
Invoke-RestMethod https://wiz5jmdko3.execute-api.ap-south-1.amazonaws.com/health
Invoke-RestMethod https://wiz5jmdko3.execute-api.ap-south-1.amazonaws.com/v1/live/latest
.\.venv\Scripts\python.exe -m pytest -q
.\scripts\check_cedar.ps1
```

## Safe screen-sharing checklist

- Close terminals showing environment variables or credentials.
- Never open `.env`, AWS credential files, secret values, or access-key pages.
- Use only synthetic tenant and invoice fixtures.
- Prefer the sanitized public dashboard for external viewers.
- Do not expose raw CloudWatch logs or private S3 evidence unless identifiers are redacted.
- State clearly that the dashboard's evaluation results are a sanitized snapshot, not live telemetry.
