from uuid import uuid4

import pytest

from task_auth import can_use_task


class InProcessTaskFixture:
    """Test-only application model. No MCP transport or real credentials."""

    def __init__(self):
        self.active_issuance: str | None = None
        self.tasks: dict[str, str] = {}
        self.completed_work: list[str] = []

    def issue_or_replace_parent(self) -> str:
        self.active_issuance = uuid4().hex
        return self.active_issuance

    def revoke_parent(self) -> None:
        self.active_issuance = None
        # Task records deliberately survive revocation.

    def _authenticate(self, presented_issuance: str) -> str | None:
        if presented_issuance == self.active_issuance:
            return self.active_issuance
        return None

    def create_task(self, presented_issuance: str) -> str:
        issuance = self._authenticate(presented_issuance)
        if issuance is None:
            raise PermissionError("inactive parent")
        task_id = uuid4().hex
        self.tasks[task_id] = issuance
        return task_id

    def perform_work(self, task_id: str, presented_issuance: str) -> None:
        if not can_use_task(
            task_issuance=self.tasks.get(task_id),
            authenticated_issuance=self._authenticate(presented_issuance),
        ):
            raise PermissionError("task not authorized")
        self.completed_work.append(task_id)


def test_revocation_preserves_task_record_but_denies_work():
    app = InProcessTaskFixture()
    parent = app.issue_or_replace_parent()
    task = app.create_task(parent)

    app.perform_work(task, parent)  # Positive control: worked before revocation.
    before = app.completed_work.copy()

    app.revoke_parent()

    assert task in app.tasks
    with pytest.raises(PermissionError):
        app.perform_work(task, parent)
    assert app.completed_work == before


def test_replacement_cannot_inherit_old_tasks_but_can_use_new_ones():
    app = InProcessTaskFixture()
    original = app.issue_or_replace_parent()
    old_task = app.create_task(original)

    replacement = app.issue_or_replace_parent()

    assert old_task in app.tasks
    for parent in (original, replacement):
        with pytest.raises(PermissionError):
            app.perform_work(old_task, parent)
        assert app.completed_work == []

    new_task = app.create_task(replacement)
    app.perform_work(new_task, replacement)
    assert app.completed_work == [new_task]
