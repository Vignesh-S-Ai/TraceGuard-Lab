// Local Cedar policy used by the TraceGuard synthetic refund harness.
permit (
    principal,
    action == TraceGuard::Action::"issueRefund",
    resource
)
when {
    principal.tenantId == resource.tenantId
};
