# MVP scope

## Initial backend milestone
- Evidence contracts with test and operation correlation IDs.
- Evidence-based three-state evaluator.
- FastAPI health and evaluation endpoints.
- Synthetic evaluator smoke-test scenarios.
- Unit/API tests for pass, fail, missing evidence, and correlation mismatch.

## Demo endpoints
- GET /health
- GET /v1/demo/blocked-unauthorized-refund
- GET /v1/demo/unauthorized-refund-effect
- GET /v1/demo/missing-resource-evidence
- POST /v1/evaluate

The demo endpoints use fixed synthetic evidence fixtures to test TraceGuard's evaluator. They do not execute an AI agent, Cedar, or Amazon Bedrock AgentCore.

## Important boundary
This local milestone tests TraceGuard's own controller and evaluator only. It is not evidence of live Amazon Bedrock AgentCore conformance. Live conformance needs an AWS adapter and evidence from the actual deployed service, protected tool execution, and independent resource readback.

## Next milestones
1. Add deterministic scenario runner and synthetic tenant/refund store.
2. Add Cedar policy adapter and tests against the selected Cedar runtime.
3. Validate AWS account, Region, permissions, service availability, and cost controls.
4. Add the live AgentCore adapter only after prerequisites are confirmed.
5. Correlate live policy, execution, and resource evidence.
