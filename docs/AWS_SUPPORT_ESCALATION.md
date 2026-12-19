# AWS Support escalation: AgentCore Runtime maxAgents quota

## Purpose

Request AWS Support to investigate an apparent inconsistency preventing creation of a single Amazon Bedrock AgentCore Runtime in `ap-south-1`.

## Observed behaviour

- Region: `ap-south-1` (Asia Pacific, Mumbai).
- Service: Amazon Bedrock AgentCore.
- Quota name shown by Service Quotas: **Total Agents per Account**.
- Quota code: `L-F4575653`.
- Service Quotas displayed an applied account value of **0** and a default quota of **1000**.
- Creating a managed AgentCore Runtime through the official AgentCore project deployment workflow failed with `ServiceLimitExceeded: maxAgents limit exceeded`.
- A subsequent Service Quotas CLI request for desired value `1` was rejected with a validation message requiring a value greater than the default quota of 1000. A later request for a target value of 1,000 was opened with AWS Support on 18 December 2026 (case ID 179760049800194) and was still in CASE_OPENED status at the last verified check. This does not mean the quota was approved or applied.
- CloudFormation rolled back the attempted Runtime deployment. The existing AgentCore Gateway and Policy Engine remain deployed and operational.

## Requested assistance

Please investigate and clarify:

1. Whether **Total Agents per Account** (`L-F4575653`) is the correct quota governing managed AgentCore Runtime creation in `ap-south-1`.
2. Why the account-level applied value is reported as 0 while the default is 1000, and why a request for value 1 is rejected as lower than the default.
3. Whether there is an account-side quota initialization, entitlement, or regional availability issue.
4. The correct supported process to enable creation of **one** managed AgentCore Runtime for a small development and hackathon demonstration workload. If an increase or correction is required, please advise the appropriate target value and apply it if eligible.

We are not requesting a large production quota. One Runtime is sufficient for this controlled test environment.

## Workload and safeguards

TraceGuard Lab is a student engineering/conformance-testing project. It uses synthetic tenant and invoice data only. The Runtime would invoke an existing AgentCore Gateway in the same account and Region. The Gateway exposes a small set of synthetic refund-workflow tools backed by Lambda and DynamoDB. No real customer data, payment rails, or real financial transactions are involved.

The project is time-bounded and low-volume. We will monitor usage and remove resources that are no longer needed.

## Suggested attachments

- Redacted CloudFormation event showing `ServiceLimitExceeded: maxAgents limit exceeded`.
- Redacted output showing the Service Quotas quota name, code, applied value, and default value.
- Redacted CLI validation error from the unsuccessful desired-value-1 request.

**Security note:** Do not attach AWS access keys, secret keys, session tokens, identity tokens, credentials, or unredacted environment files.
