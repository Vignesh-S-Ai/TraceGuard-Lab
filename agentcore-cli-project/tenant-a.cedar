permit (
    principal is AgentCore::IamEntity,
    action in [
        AgentCore::Action::"RefundTools___read_invoice",
        AgentCore::Action::"RefundTools___approve_refund"
    ],
    resource == AgentCore::Gateway::"arn:aws:bedrock-agentcore:ap-south-1:913039435981:gateway/traceguard-default-traceguardgateway-3volh0pzoq"
)
when {
    principal.id like "arn:aws:sts::913039435981:assumed-role/TraceGuardTenantA*" &&
    context.input.invoiceId == "invoice-a-001"
};
