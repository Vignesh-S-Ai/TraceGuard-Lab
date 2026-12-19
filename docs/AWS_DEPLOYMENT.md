# AWS deployment and verification notes

## Deployed resources

- Region: ap-south-1
- CloudFormation stack: AgentCore-TraceGuard-default
- Gateway: traceguard-default-traceguardgateway-3volh0pzoq
- Policy Engine: TraceGuard_default_TraceGuardPolicyEngine-71b9mqnv3b
- DynamoDB: TraceGuardInvoices
- Lambda: traceguard-refund-tools
- S3 evidence bucket: traceguard-evidence-913039435981-ap-south-1

## Verified deployment state

The Gateway reports READY and the Policy Engine reports ACTIVE. The initial Gateway, target, and policy deployment completed successfully. A later managed Runtime creation attempt was rolled back, so the stack's latest overall status is UPDATE_ROLLBACK_COMPLETE; the Gateway, Policy Engine, Lambda target, and DynamoDB table remain deployed and verified. The DynamoDB table is ACTIVE. The private evidence bucket blocks public access, uses SSE-S3 default encryption, and expires run objects after 30 days.

## Managed Runtime quota

The managed AgentCore Runtime creation failed with ServiceLimitExceeded: maxAgents limit exceeded for account 913039435981. CloudFormation rolled back to UPDATE_ROLLBACK_COMPLETE. The existing Gateway and Policy Engine resources remain intact. Do not claim that a managed Runtime was deployed.

The fallback is a local Strands process that connects to the deployed AgentCore Gateway using the two dedicated synthetic tenant profiles. This preserves live AWS authorization testing while the account quota remains unavailable.

## Public demonstration dashboard

The public read-only FastAPI showcase runs on ECS/Fargate behind HTTPS API Gateway and a VPC-attached Lambda origin proxy. The ECS security group allows TCP 8001 only from the proxy Lambda security group. The proxy discovers the running task ENI through a private ECS interface endpoint. The dashboard serves a sanitized evaluation snapshot; public agent chat and scenario execution are disabled.

- Public dashboard: https://wiz5jmdko3.execute-api.ap-south-1.amazonaws.com/dashboard
- Health: https://wiz5jmdko3.execute-api.ap-south-1.amazonaws.com/health
- Direct ECS public-IP access on TCP 8001 is expected to fail.

## Live temporal test evidence

The captured run contains nine scenarios. Each operation has a unique test ID and operation ID. The harness captures the Gateway result and reads the protected DynamoDB record consistently before and after each tool call. Allowed Lambda executions are correlated to structured Lambda log events. Denied calls are identified from explicit Gateway authorization-denial responses; absence of Lambda logs is not treated as proof by itself.

The evaluator report records 9/9 PASS, 100% evidence completeness, 100% resource-effect agreement, 100% seeded-denial detection, and 100% benign-task completion for this one controlled run. These are initial conformance results, not statistical generalization or a claim of universal security.

## Re-run

```powershell
python .\scripts\run_temporal_with_resource_effect.py
python .\scripts\evaluate_live_report.py .\reports\live-temporal-conformance-<run-id>.json
```


