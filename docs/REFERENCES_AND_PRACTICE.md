# TraceGuard AI: documentation and practice links

This page collects the primary project entry points and the official technical references used to understand, operate, and explain the system.

## Project entry points

- [Repository](https://github.com/Vignesh-S-Ai/TraceGuard-Lab)
- [Public dashboard](https://wiz5jmdko3.execute-api.ap-south-1.amazonaws.com/dashboard)
- [Local interactive dashboard](http://127.0.0.1:8001/dashboard) â€” available while the API is running on VICTUS.
- [Local API health](http://127.0.0.1:8001/health)
- [Local API documentation](http://127.0.0.1:8001/docs)
- [Public evaluation snapshot](https://wiz5jmdko3.execute-api.ap-south-1.amazonaws.com/dashboardevaluation.json)

The public dashboard is a sanitized evaluation snapshot served by the read-only ECS/FastAPI showcase through API Gateway and the VPC Lambda proxy. It is not live telemetry and does not expose the private AWS evidence bucket.

## Official AWS references

- [Amazon Bedrock AgentCore documentation](https://docs.aws.amazon.com/bedrock-agentcore/)
- [AgentCore Gateway](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/gateway.html)
- [AgentCore Policy](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy.html)
- [AgentCore Runtime](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime.html)
- [AWS Lambda documentation](https://docs.aws.amazon.com/lambda/)
- [Amazon DynamoDB documentation](https://docs.aws.amazon.com/amazondynamodb/)
- [Amazon CloudWatch documentation](https://docs.aws.amazon.com/cloudwatch/)
- [AWS Secrets Manager documentation](https://docs.aws.amazon.com/secretsmanager/)
- [AWS Service Quotas documentation](https://docs.aws.amazon.com/servicequotas/)

## Agent and model references

- [Strands Agents documentation](https://strandsagents.com/latest/documentation/docs/)
- [Strands Agents GitHub](https://github.com/strands-agents/sdk-python)
- [Google Gemini API documentation](https://ai.google.dev/gemini-api/docs)
- [Google Gen AI Python SDK](https://github.com/googleapis/python-genai)

## Policy and security practice

- [Cedar policy language](https://docs.cedarpolicy.com/)
- [Cedar GitHub](https://github.com/cedar-policy/cedar)
- [AWS IAM documentation](https://docs.aws.amazon.com/iam/)
- [AWS IAM policy evaluation logic](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)

## Suggested hands-on practice sequence

1. Read the project write-up and AWS deployment notes.
2. Run the automated tests from the repository root: .venv/Scripts/python.exe -m pytest -q
3. Run the local Cedar policy check: scripts/check_cedar.ps1
4. Start the FastAPI service and inspect /docs.
5. Open the local dashboard and compare it with the public snapshot.
6. Review the latest live conformance report in reports/ on VICTUS.
7. Walk through the demo script and presentation before recording.

## Security reminders

- Never place API keys, AWS access keys, secret keys, session tokens, or .env files in the repository or presentation.
- Do not publish raw reports containing account identifiers or run-specific evidence.
- Use synthetic tenants and invoice fixtures only.
- Do not describe the public snapshot as live telemetry.

