def can_use_task(
    *,
    task_issuance: str | None,
    authenticated_issuance: str | None,
) -> bool:
    return (
        task_issuance is not None
        and authenticated_issuance is not None
        and task_issuance == authenticated_issuance
    )
