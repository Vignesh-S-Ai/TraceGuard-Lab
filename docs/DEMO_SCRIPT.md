# TraceGuard Lab: 2 minute 40 second demo script

## Recording plan

Keep the screen recording under three minutes. Use the local dashboard at `http://127.0.0.1:8001/dashboard`, a PowerShell terminal, and the public repository. Do not display AWS credentials, access keys, session tokens, or the AWS credentials file.

### 0:00–0:20 | The problem

**Say:**
"Volunteer groups may use AI-assisted workflows to approve winter-relief supplier reimbursements across organisations. A policy decision alone does not prove that a tool was blocked or that protected resources stayed unchanged. TraceGuard tests those authorization and session-isolation controls with evidence-backed PASS, FAIL, or INCONCLUSIVE verdicts. This prototype tests the control layer using synthetic invoices; it is not a relief inventory or delivery application."

### 0:20–0:45 | AWS architecture

Show the architecture in the README or AWS console resource list.

**Say:**
"TraceGuard uses a real Amazon Bedrock AgentCore Gateway and Policy Engine in Mumbai. The Gateway exposes synthetic invoice tools implemented by Lambda. DynamoDB stores the test state. CloudWatch provides execution and policy evidence, and a private S3 bucket stores the evidence bundle."

### 0:45–1:10 | Evidence dashboard

Open the dashboard and point to the nine scenarios and the metrics.

**Say:**
"The evaluator correlates each operation by a test ID and operation ID. It combines Gateway authorization results, Lambda execution evidence when a target runs, and independent consistent DynamoDB readbacks. Missing logs do not automatically become a security failure."

### 1:10–1:35 | Temporal sequence

Show the saved run report or run the temporal test script.

**Say:**
"First, Tenant A tries to issue a refund before approval. The Gateway denies it, and the invoice remains unchanged. Tenant A then approves the invoice. The same principal and session can now issue the refund, and DynamoDB confirms the state transition."

### 1:35–2:00 | Principal isolation

Point to the same textual session ID used by the two tenant profiles in the report.

**Say:**
"Next, Tenant B reuses the same textual policy-session ID. It cannot inherit Tenant A's approval history. A denied cross-tenant approval also does not unlock a refund. Tenant B can complete its own invoice's approval and refund sequence."

### 2:00–2:25 | Results and evidence

Show the final dashboard and the S3 evidence object listing, without opening credentials or unrelated account details.

**Say:**
"In this controlled run, all nine expected scenarios passed. Every scenario had complete correlated evidence and the observed resource effects matched expectations. These are initial results from one fixed run, not a universal security guarantee."

### 2:25–2:40 | Honest limitation and close

**Say:**
"The account currently has a zero quota for managed AgentCore Runtime creation, so the Strands client runs locally while exercising the live AWS Gateway and Policy Engine. The deployment limitation is documented in the repository. TraceGuard's contribution is the repeatable, evidence-correlated conformance workflow."

## Final recording checklist

- [ ] Show the live dashboard and all nine scenarios.
- [ ] Show the Gateway and Policy Engine are READY/ACTIVE.
- [ ] Show one denied operation and one allowed operation.
- [ ] Show independent DynamoDB readback evidence.
- [ ] Show the public GitHub repository.
- [ ] Keep the final video below 3 minutes.
- [ ] Do not show credentials, account login screens, or secret configuration.
- [ ] Disclose AI coding assistance in the submission if required by the event rules.
