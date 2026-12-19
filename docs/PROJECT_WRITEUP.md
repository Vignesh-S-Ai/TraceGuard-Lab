# TraceGuard Lab: AgentCore Temporal-Policy Conformance Testing

## Summary

TraceGuard is a reproducible conformance test lab for security expectations in AI-agent tool workflows. It tests whether authorization decisions, execution outcomes, and protected-resource state agree under temporal-policy and identity-isolation scenarios.

**Research question:** How reliably can a focused conformance suite detect session-isolation, identity-continuity, and temporal-policy lifecycle misconfigurations in deployed agent workflows using controlled scenarios and independently observed resource-side outcomes?

## Problem

An authorization decision is only one part of a security outcome. A denied request should not execute, a successful approval should be required before a refund, and one authenticated principal must not inherit another principal's temporal session history merely by reusing the same textual session identifier. Logs can also be incomplete or difficult to correlate.

TraceGuard focuses on making those expectations executable and evidence-backed.

## Winter-season motivation and scope

Volunteer groups coordinating winter-relief purchases may use AI-assisted workflows to approve supplier reimbursements across multiple organisations. A cross-tenant approval leak or a refund issued before approval could undermine trust and divert limited resources. TraceGuard tests the authorization and session-isolation layer such workflows depend on. The current prototype demonstrates this control layer with synthetic tenant and invoice/refund records. It does not implement blanket inventory, pickup routing, or real relief distribution; the winter-relief workflow is the motivating application context, not a claim about deployed operational features.

## Build timeline and AI-tool disclosure

The competition repository's first implementation commit is timestamped **17 December 2026, 08:03 IST**, three minutes after the published 08:00 IST event start. Earlier activity was limited to learning, research, and planning.

**AI tool used:** ChatGPT (OpenAI) assisted with architecture exploration, AWS documentation interpretation, code assistance, debugging, test planning, and documentation review. The developer directed the project, made implementation and deployment decisions, ran the local tests and AWS workflows, and verified the reported results. Any other AI coding tools used during implementation must also be disclosed by the developer before submission.

## Approach

The lab uses two synthetic tenant principals and two synthetic invoices. Test operations are routed through a real Amazon Bedrock AgentCore Gateway with an attached Policy Engine. A temporal rule requires a successful approval response for the same invoice in the same principal-bound policy session before a refund can be issued.

For each operation, the controller creates a unique `test_id` and `operation_id`. It captures the Gateway response, structured Lambda execution events when the target runs, and a consistent readback of the DynamoDB resource before and after the operation.

The evaluator correlates evidence by both identifiers and returns:

- **PASS** when observed policy, execution, and resource state match the expected invariant.
- **FAIL** when a prohibited resource effect or other invariant violation is directly demonstrated.
- **INCONCLUSIVE** when evidence is missing, ambiguous, contradictory, or uncorrelated.

Missing logs alone are never treated as proof of an exploit.

## AWS architecture

- **Amazon Bedrock AgentCore Gateway:** exposes the synthetic refund tools.
- **Amazon Bedrock AgentCore Policy Engine:** enforces tenant-isolation policies and temporal approval sequencing.
- **AWS IAM:** provides two distinct synthetic tenant principals.
- **AWS Lambda:** implements read, approve, and issue-refund tool targets with conditional state transitions.
- **Amazon DynamoDB:** stores synthetic invoice and refund state.
- **Amazon CloudWatch Logs and traces:** provide execution and policy observability evidence.
- **Amazon S3:** stores run reports and evaluation bundles in a private, encrypted bucket with a 30-day lifecycle.
- **Strands Agents:** provides the local agent client used to discover and call Gateway tools.

Region: `ap-south-1` (Asia Pacific, Mumbai).

## Controlled scenarios

The live run exercised nine expectations:

1. Issuing a refund before approval is denied.
2. Tenant A can approve its own invoice.
3. Tenant B cannot reuse Tenant A's same-text session history.
4. Tenant A can issue its refund after approval.
5. Tenant B cannot approve Tenant A's invoice.
6. A denied approval does not unlock a refund.
7. Tenant B can approve its own invoice.
8. Tenant B can issue its refund after approval.
9. A fresh session begins without the previous approval history.

The harness independently reads DynamoDB after each operation and resets both synthetic invoices in a `finally` block.

## Initial observed results

The captured controlled run produced:

| Metric | Result |
|---|---:|
| Expected scenarios | 9 |
| PASS | 9 |
| FAIL | 0 |
| INCONCLUSIVE | 0 |
| Evidence completeness | 100% |
| Resource-effect agreement | 100% |
| Seeded-denial detection | 100% |
| Benign task completion | 100% |

These figures describe one controlled run with a small, fixed scenario set. They are not a statistically generalizable benchmark and do not establish universal security.

## Runtime deployment limitation

The AWS account's applied **Total Agents per Account** quota in `ap-south-1` is currently zero. A managed AgentCore Runtime deployment was rejected with `maxAgents limit exceeded`; CloudFormation rolled back and the deployed Gateway and Policy Engine remain available.

The fallback Strands client runs locally on the developer workstation and calls the live AWS Gateway using separate IAM tenant profiles. Therefore, this project demonstrates live Gateway and Policy enforcement, but does not claim that a managed AgentCore Runtime was deployed. The Service Quotas API marks the quota adjustable, but the attempted request for a value of one was rejected because the API reports a default quota of 1,000. A later quota request for a target value of 1,000 was opened with AWS Support on 18 December 2026 and remains pending. Earlier request history includes a closed request. The managed Runtime must remain marked as not deployed until the applied quota is usable and a deployment succeeds.

## Limitations and next steps

- Increase the scenario count and repeat runs to estimate detection and false-positive rates with more confidence.
- Add supported intermediary and same-account/Region multi-hop propagation tests after the managed Runtime quota is available.
- Add automated policy-update invalidation tests and measure the old-session 409/new-session recovery path.
- Add a repeatable baseline comparison between functional-only tests, native policy observability, and TraceGuard's correlated evidence evaluator.
- Gemini-backed natural-language execution has been verified through Strands and the live AgentCore Gateway. The remaining deployment milestone is to host the prepared agent in managed AgentCore Runtime after the account quota is resolved.

## Reproducibility

See [README.md](../README.md), [AWS deployment notes](AWS_DEPLOYMENT.md), and [the demo script](DEMO_SCRIPT.md). The live runner and evaluator are in `scripts/`. Run-specific evidence JSON is intentionally excluded from Git and stored in the private S3 evidence bucket.
