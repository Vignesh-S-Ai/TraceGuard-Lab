import temporal_conformance_smoke as lab


_original_invoke = lab.invoke


def _invoke_with_independent_readback(profile, principal, session_id, tool_name, invoice_id, expected, label):
    before = lab.table.get_item(
        Key={"invoiceId": invoice_id},
        ConsistentRead=True,
    ).get("Item")
    record = _original_invoke(
        profile, principal, session_id, tool_name, invoice_id, expected, label
    )
    after = lab.table.get_item(
        Key={"invoiceId": invoice_id},
        ConsistentRead=True,
    ).get("Item")
    record["resource_before"] = before
    record["resource_after"] = after
    record["resource_effect"] = "CHANGED" if before != after else "UNCHANGED"
    record["expected_resource_effect"] = "CHANGED" if expected == "ALLOW" else "UNCHANGED"
    print(
        f"INDEPENDENT_EFFECT: {label} => {record['resource_effect']} "
        f"(expected {record['expected_resource_effect']})"
    )
    return record


lab.invoke = _invoke_with_independent_readback
lab.main()
