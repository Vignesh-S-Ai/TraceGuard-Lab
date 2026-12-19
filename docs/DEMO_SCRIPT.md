# TraceGuard AI: demo script

Keep the recording under three minutes. Use the public read-only dashboard as the stable external view: https://wiz5jmdko3.execute-api.ap-south-1.amazonaws.com/dashboard. The interactive local dashboard and Strands client run on VICTUS.

## 0:00-0:25 | Problem
"A policy decision alone does not prove that a tool was blocked or protected state stayed unchanged. TraceGuard correlates authorization, execution, and independent resource-state evidence for AI-agent workflows. The prototype uses synthetic tenant and invoice fixtures."

## 0:25-0:55 | Architecture
"Gemini provides reasoning, Strands orchestrates, and the deployed Amazon Bedrock AgentCore Gateway and Policy Engine enforce tool access. Lambda executes synthetic refund tools, DynamoDB stores protected state, CloudWatch records evidence, and private S3 stores the detailed run bundle."

## 0:55-1:25 | Evidence dashboard
Show the nine controlled scenarios and explain PASS, FAIL, and INCONCLUSIVE. Explain that missing logs alone are not proof of an exploit.

## 1:25-2:10 | Temporal authorization
Show recorded evidence of Tenant A being denied before approval, approving its own invoice, then completing the allowed operation. Show independent DynamoDB before/after readback. Avoid new mutations during the recording unless you deliberately run and reset the fixtures.

## 2:10-2:40 | Tenant isolation and results
Show Tenant B cannot inherit Tenant A's approval history through the same textual session ID. State the controlled result: 9 PASS, 0 FAIL, 0 INCONCLUSIVE. This is one fixed scenario run, not a universal security guarantee.

## 2:40-3:00 | Deployment limitation
"The AgentCore Gateway is READY and Policy Engine ACTIVE in Mumbai. Managed AgentCore Runtime is not deployed because the account's applied quota is zero. The Strands client runs locally on VICTUS and calls the live Gateway. The public ECS showcase is read-only and disables agent actions."

## Recording checklist

- [ ] Show the live public dashboard and nine sanitized scenarios.
- [ ] Show Gateway READY and Policy Engine ACTIVE.
- [ ] Show recorded denied and allowed operations plus DynamoDB readback evidence.
- [ ] State the managed Runtime quota limitation honestly.
- [ ] Do not show credentials, secret configuration, AWS login pages, or private evidence.
- [ ] Disclose AI coding assistance according to event rules.
