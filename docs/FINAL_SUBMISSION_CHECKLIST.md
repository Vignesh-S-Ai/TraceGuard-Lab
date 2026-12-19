# TraceGuard AI: final submission checklist

## Verified implementation

- [x] Gemini-backed Strands client calls the live AgentCore Gateway.
- [x] AgentCore Gateway deployed and READY in ap-south-1.
- [x] AgentCore Policy Engine deployed and ACTIVE / ENFORCE.
- [x] Synthetic tenant authorization and temporal approval checks.
- [x] Lambda-backed refund tools and independent DynamoDB state readback.
- [x] Latest controlled conformance run: 9 PASS, 0 FAIL, 0 INCONCLUSIVE.
- [x] Automated test suite: 29 passed.
- [x] Cedar policy check: same-tenant ALLOW and cross-tenant DENY.
- [x] Public read-only dashboard deployed through API Gateway -> VPC Lambda proxy -> ECS/Fargate.
- [x] ECS application ingress restricted to the proxy Lambda security group.
- [x] Public agent chat and scenario execution blocked.
- [x] Proxy logs, 14-day retention, and CloudWatch error/throttle alarms configured.
- [x] README, deployment notes, runbook, submission brief, and presentation source updated.

## Remaining external dependency

- [ ] AWS resolves the applied AgentCore Runtime quota of zero.
- [ ] Deploy and invoke the managed AgentCore Runtime only after quota approval.
- [ ] Capture Runtime invocation evidence and update claims only after successful verification.

Do not mark these items complete until AWS reports usable quota and the Runtime invocation succeeds.

## Final quality checks

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\scripts\check_cedar.ps1
Invoke-RestMethod https://wiz5jmdko3.execute-api.ap-south-1.amazonaws.com/health
Invoke-RestMethod https://wiz5jmdko3.execute-api.ap-south-1.amazonaws.com/v1/live/latest
```

## Recording checklist

- [ ] Show the dashboard, one denied action, one allowed action, and independent DynamoDB evidence from the controlled report.
- [ ] Show Gateway READY and Policy Engine ACTIVE.
- [ ] State that the managed AgentCore Runtime is quota-blocked and not deployed.
- [ ] Do not expose credentials, secret configuration, AWS login pages, or private evidence.
- [ ] Disclose AI assistance and other AI tools according to event rules.

## Submission honesty rules

- The public dashboard displays a sanitized evaluation snapshot, not live telemetry.
- The local Strands agent is not a managed AgentCore Runtime.
- The 9/9 result is one controlled run with a small fixed scenario set, not a statistically generalizable benchmark or universal security guarantee.
- The prototype uses synthetic invoices and tenant identities. It does not process real payments or relief transactions.
