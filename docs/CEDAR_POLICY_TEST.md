# Cedar policy test

TraceGuard's first Cedar policy checks tenant isolation.

- Alice belongs to tenant A.
- Invoice A belongs to tenant A.
- Invoice B belongs to tenant B.
- Alice reading Invoice A should ALLOW.
- Alice reading Invoice B should DENY.

Run from the repository root:

```powershell
.\scripts\check_cedar.ps1
```

This validates the local Cedar policy engine and policy model. It is not by itself a live Amazon Bedrock AgentCore test.
