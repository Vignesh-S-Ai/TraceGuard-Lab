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

The public read-only FastAPI showcase is hosted on ECS/Fargate behind HTTPS API Gateway and a VPC-attached Lambda origin proxy:

- **Public dashboard:** https://wiz5jmdko3.execute-api.ap-south-1.amazonaws.com/dashboard
- The public snapshot contains scenario labels, expected/observed decisions, resource-effect outcomes, verdicts, and aggregate metrics only.
- It excludes account ARNs, test/operation identifiers, credentials, and detailed evidence. Full run evidence remains in the separate private, encrypted evidence bucket.
- The dashboard serves a sanitized evaluation snapshot, not live telemetry. Public agent chat and scenario execution are disabled. The interactive local operator workflow remains available on VICTUS.

## Run tests

```powershell
python -m pytest -q
.\scripts\check_cedar.ps1
```

## Model provider configuration

The Strands agent uses one provider factory in `agentcore-cli-project/app/agent/model/load.py`. Agent orchestration, Gateway tools, authorization policies, and investigation prompts are provider-independent.

Configure the model with environment variables (never commit API keys):

```powershell
$env:TRACEGUARD_LLM_PROVIDER = "gemini"
$env:TRACEGUARD_GEMINI_MODEL_ID = "gemini-3.5-flash-lite"
$env:GEMINI_API_KEY = "<set securely in your local shell>"
```

To move to Amazon Bedrock later, change only the provider configuration and model ID:

```powershell
$env:TRACEGUARD_LLM_PROVIDER = "bedrock"
$env:TRACEGUARD_BEDROCK_MODEL_ID = "<model or inference-profile ID approved for this account>"
$env:AWS_REGION = "ap-south-1"
```

The AgentCore runtime project declares both provider SDKs. Local development uses the same factory; `google-genai` is installed in the ignored `.tools/gemini-sdk/` directory to avoid changing dependencies of an already-running local API process. The `.env.example` file documents variable names only and contains no credentials.
## Run the local Strands agent against the live Gateway

List the tools exposed to each authenticated synthetic tenant:

```powershell
python .\scripts\run_strands_gateway_agent.py --profile traceguard-tenant-a --list-tools
python .\scripts\run_strands_gateway_agent.py --profile traceguard-tenant-b --list-tools
```

The natural-language integration was verified with Gemini through Strands and the live AgentCore Gateway. Gemini supplies reasoning; AgentCore Gateway and its Policy Engine continue to enforce tool authorization. The deterministic conformance harness does not depend on model inference.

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


## Final submission materials

- [References and practice links](docs/REFERENCES_AND_PRACTICE.md)
- [Final demo runbook](docs/FINAL_DEMO_RUNBOOK.md)
- [Final submission checklist](docs/FINAL_SUBMISSION_CHECKLIST.md)
- [Final presentation (PPTX)](deliverables/TraceGuard_AI_Final_Presentation.pptx)
- [Final presentation (PDF)](deliverables/TraceGuard_AI_Final_Presentation.pdf)
- [Complete submission package (ZIP)](deliverables/TraceGuard_AI_Final_Submission_Pack.zip)


## Public deployment security boundary

The public HTTPS dashboard is served through API Gateway -> the VPC-attached `traceguard-origin-proxy` Lambda -> the ECS task private ENI. The ECS security group permits TCP 8001 only from the proxy Lambda security group. The Lambda discovers the current RUNNING task with ECS ListTasks/DescribeTasks through a private ECS interface VPC endpoint, so ordinary task replacement does not require a manual IP update. A last-known private-IP fallback is configured for temporary ECS control-plane discovery failures. Direct public access to the ECS origin was tested and timed out; the HTTPS dashboard remains operational. Public mode serves only the sanitized evaluation snapshot and disables operator actions at the application layer.


