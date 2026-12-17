// TraceGuard's first Cedar policy: a caller can read only invoices
// belonging to the same tenant. This is a local policy-engine test.
permit (
    principal,
    action == TraceGuard::Action::"readInvoice",
    resource
)
when {
    principal.tenantId == resource.tenantId
};
