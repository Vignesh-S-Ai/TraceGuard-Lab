# TraceGuard Lab: submission brief

## One-line pitch

An evidence-based conformance test lab that checks whether AI-agent authorization decisions, tool execution, and protected-resource state agree under temporal approval and tenant-isolation rules.

## Problem and winter-season motivation

Volunteer groups coordinating winter-relief purchases may use AI-assisted workflows to approve supplier reimbursements across multiple organisations. A cross-tenant approval leak or a refund issued before approval could undermine trust and divert limited resources.

TraceGuard tests the authorization and session-isolation layer such workflows depend on. The current prototype demonstrates the control layer with synthetic tenant and invoice/refund records. It does not implement blanket inventory, pickup routing, real payments, or relief distribution.

## What works

- Nine controlled live scenarios against an Amazon Bedrock AgentCore Gateway and attached Policy Engine.
- Two distinct authenticated synthetic tenant principals tested with the same textual policy-session ID.
- Temporal approval-before-refund checks, cross-tenant denial, denied-action handling, and fresh-session behaviour.
- Correlated Gateway responses, Lambda execution events when the target runs, and independent consistent DynamoDB readbacks.
- PASS / FAIL / INCONCLUSIVE evaluation semantics. Missing logs alone are not treated as proof of an exploit.
- Local FastAPI dashboard and deterministic Cedar policy harness.

## Observed verification

- Automated tests: 29 passed.
- Cedar: same-tenant ALLOW and cross-tenant DENY.
- Latest controlled live run: 9 PASS, 0 FAIL, 0 INCONCLUSIVE.
- Evidence completeness and resource-effect agreement: 100% for this single controlled run. These are initial results, not a statistically generalizable benchmark.

## AWS implementation

- Gemini-backed Strands agent client with Amazon Bedrock AgentCore Gateway and Policy Engine, Mumbai (ap-south-1).
- AWS IAM synthetic tenant principals.
- AWS Lambda tool target.
- Amazon DynamoDB synthetic resource state.
- Amazon CloudWatch logs and traces.
- Private Amazon S3 evidence bucket with public access blocked, default encryption, and 30-day lifecycle.
- Public read-only FastAPI showcase on ECS/Fargate behind HTTPS API Gateway and a VPC-attached Lambda origin proxy; direct ECS application-port ingress is restricted to the proxy security group. The dashboard serves a sanitized evaluation snapshot.

**Deployment limitation:** AWS rejected managed AgentCore Runtime creation because the account's applied maxAgents quota is zero. The deployed Gateway and Policy Engine remain operational. Gemini-backed Strands runs locally on VICTUS and calls the live Gateway; the public ECS/FastAPI showcase serves only sanitized read-only data and disables agent actions. This submission does not claim a managed AgentCore Runtime.

## Links

- Repository: https://github.com/Vignesh-S-Ai/TraceGuard-Lab
- Public dashboard: https://wiz5jmdko3.execute-api.ap-south-1.amazonaws.com/dashboard
- Public health check: https://wiz5jmdko3.execute-api.ap-south-1.amazonaws.com/health
- Local interactive dashboard for recording: http://127.0.0.1:8001/dashboard

## AI-tool disclosure

ChatGPT (OpenAI) assisted with architecture exploration, AWS documentation interpretation, code assistance, debugging, test planning, and documentation review. The developer directed the project, made implementation and deployment decisions, ran tests and AWS workflows, and verified the results. Add any other AI coding tools used by the team before submitting.

## Demo video

Keep the YouTube recording under three minutes. Show the working dashboard, one denied action, one allowed action, the same-session cross-tenant isolation scenario, AWS services, and the documented Runtime limitation. Set the video to Public or Unlisted and verify it in a signed-out browser before submitting.

