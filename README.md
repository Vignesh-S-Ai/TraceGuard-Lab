# TraceGuard Lab

**Evidence-based conformance testing for AI-agent authorization workflows.**

TraceGuard executes controlled authorization scenarios, evaluates policy and execution evidence, and independently checks protected-resource state. Every operation receives a **PASS**, **FAIL**, or **INCONCLUSIVE** verdict.

## Winter-season motivation and scope

Volunteer groups coordinating winter-relief purchases may use AI-assisted workflows to approve supplier reimbursements across multiple organisations. A cross-tenant approval leak or a refund issued before approval could undermine trust and divert limited resources. TraceGuard tests the authorization and session-isolation layer such workflows depend on. The current prototype demonstrates this with synthetic tenant and invoice/refund records; it does **not** implement blanket inventory, pickup routing, or real relief distribution.

## Current live AWS deployment

The project is connected to real AWS resources in **Asia Pacific (Mumbai), `ap-south-1`**:

- Amazon Bedrock AgentCore Gateway: READY
- Amazon Bedrock AgentCore Policy Engine: ACTIVE
- Two AgentCore tenant-isolation policies
- Lambda-backed synthetic refund tools
- DynamoDB table `TraceGuardInvoices`
- CloudWatch evidence logs and spans
- Private S3 evidence bucket with public access blocked, SSE-S3 encryption, and 30-day evidence expiry
- Local Strands agent client connected to the live Gateway

The live conformance harness completed **9 of 9 expected scenarios**. It tested temporal approval sequencing, principal-bound session history, cross-tenant denial, denied-action semantics, and fresh-session behaviour. The evaluator correlated Gateway responses, Lambda execution events where applicable, and independent consistent DynamoDB readbacks. The synthetic invoices were reset after the run.

Latest local evidence is stored under `reports/` (ignored by Git because it may contain run-specific identifiers). The evidence bundle is also uploaded to the private S3 bucket.

## AgentCore Runtime quota limitation

A managed AgentCore Runtime deployment was attempted through the official AgentCore project workflow. AWS rejected the Runtime resource because the account's **maxAgents quota is exceeded**. CloudFormation completed rollback; the Gateway and Policy Engine remain deployed and READY/ACTIVE.

To keep the project moving, the Strands test agent currently runs locally on the developer workstation and calls the live AgentCore Gateway using separate authenticated tenant profiles. This still exercises AWS Gateway and Policy enforcement, but it is **not represented as a deployed AgentCore Runtime**. A Runtime deployment can be added if AWS raises the account quota.

## Dashboard

Start the local API:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
uvicorn traceguard.api:app --reload
```

Open:

- Dashboard: http://127.0.0.1:8001/dashboard
- Live evaluation JSON: http://127.0.0.1:8001/v1/live/latest
- API explorer: http://127.0.0.1:8001/docs

The dashboard reads the latest local evaluation report produced from captured AWS evidence.

### Public demo dashboard

A sanitized, static snapshot of the latest controlled AWS run is hosted on Amazon S3 website hosting:

- **Public dashboard:** http://traceguard-showcase-913039435981-ap-south-1.s3-website.ap-south-1.amazonaws.com/
- The public snapshot contains scenario labels, expected/observed decisions, resource-effect outcomes, verdicts, and aggregate metrics only.
- It excludes account ARNs, test/operation identifiers, credentials, and detailed evidence. Full run evidence remains in the separate private, encrypted evidence bucket.
- This is a published snapshot, not a live API. The interactive FastAPI dashboard remains available locally at the URLs above.

## Run tests

```powershell
python -m pytest -q
.\scripts\check_cedar.ps1
```

## Run the local Strands agent against the live Gateway

List the tools exposed to each authenticated synthetic tenant:

```powershell
python .\scripts\run_strands_gateway_agent.py --profile traceguard-tenant-a --list-tools
python .\scripts\run_strands_gateway_agent.py --profile traceguard-tenant-b --list-tools
```

A model-backed natural-language run is optional and depends on Bedrock model invocation permissions and an enabled inference profile in the AWS account. The deterministic conformance harness does not depend on model inference.

## Re-run live temporal conformance

```powershell
python .\scripts\run_temporal_with_resource_effect.py
python .\scripts\evaluate_live_report.py .\reports\live-temporal-conformance-<run-id>.json
```

The harness uses two synthetic IAM principals and a shared textual policy-session ID to test principal isolation. It performs consistent reads of DynamoDB before and after every operation. It resets both test invoices in a `finally` block.

## Local Cedar-backed lab

The local lab invokes the pinned Cedar CLI against synthetic tenant/refund fixtures. It uses no AWS calls, payment rails, or real customer data.

```powershell
Invoke-RestMethod http://127.0.0.1:8001/v1/lab/same-tenant-refund
Invoke-RestMethod http://127.0.0.1:8001/v1/lab/cross-tenant-refund
Invoke-RestMethod http://127.0.0.1:8001/v1/lab/unsafe-target-effect
Invoke-RestMethod http://127.0.0.1:8001/v1/lab/missing-resource-evidence
```

Local Cedar scenarios are labelled `LOCAL_SYNTHETIC_CEDAR_HARNESS_NOT_LIVE_AGENTCORE`.

## Submission materials

- [Project write-up](docs/PROJECT_WRITEUP.md)
- [Under-three-minute demo script](docs/DEMO_SCRIPT.md)
- [AWS deployment notes](docs/AWS_DEPLOYMENT.md)
- [AWS Support quota escalation draft](docs/AWS_SUPPORT_ESCALATION.md)
- [Submission brief](docs/SUBMISSION_BRIEF.md)

## Evidence and verdict semantics

A verdict is based on evidence correlated to the same `test_id` and `operation_id`.

- **PASS:** the expected policy outcome, execution behaviour, and independent resource state agree.
- **FAIL:** a prohibited resource effect occurred or an invariant was demonstrably violated, even if another log source is missing.
- **INCONCLUSIVE:** evidence is absent, ambiguous, contradictory, or cannot be correlated.

Missing logs alone are not proof of an exploit. A policy decision alone does not prove the resource state.

## Safety and scope

- Synthetic tenants and invoice records only.
- No real customer data, payment rails, or financial transactions.
- AWS-managed identity tokens are opaque and must never be forged, decoded, modified, set, or stripped.
- Cross-account and cross-Region propagation are not treated as supported test cases.
- S3 evidence is private, encrypted at rest, and configured for 30-day expiry.
- Do not commit AWS credentials, session tokens, local reports, or generated binaries.

## Cedar policy check

The local Cedar CLI is pinned to 4.12.0 and stored under `.tools/cedar/` (ignored by Git). Its official release archive was SHA-256 verified before extraction.

```powershell
.\scripts\check_cedar.ps1
```
