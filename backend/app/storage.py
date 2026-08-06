import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from app.business_rules import compute_overdue
from app.models import (
    Comment,
    CommentCreate,
    TaskCreate,
    TaskPriority,
    TaskResponse,
    TaskStatus,
    TaskUpdate,
)

DATA_FILE = Path(__file__).resolve().parent / "data" / "tasks.json"


def _load_tasks() -> dict[str, TaskResponse]:
    if not DATA_FILE.exists():
        return {}

    with DATA_FILE.open("r", encoding="utf-8") as f:
        raw = json.load(f)

    return {task_id: TaskResponse.model_validate(data) for task_id, data in raw.items()}


def _save_tasks() -> None:
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with DATA_FILE.open("w", encoding="utf-8") as f:
        json.dump(
            {task_id: task.model_dump(mode="json") for task_id, task in _tasks.items()},
            f,
            indent=2,
        )


_tasks: dict[str, TaskResponse] = _load_tasks()


def add_task(payload: TaskCreate) -> TaskResponse:
    """Create and persist a new task.

    Generates a new UUID id and, for any comments included in ``payload``,
    sequential integer ids (1-based) and a shared creation timestamp.
    ``created_at`` and ``updated_at`` are both set to the current UTC time.

    Args:
        payload (TaskCreate): Validated task creation data.

    Returns:
        TaskResponse: The newly created and persisted task.
    """
    now = datetime.now(timezone.utc)
    task_id = str(uuid.uuid4())
    comments = [
        Comment(id=index + 1, text=comment.text, created_at=now)
        for index, comment in enumerate(payload.comments)
    ]
    task = TaskResponse(
        id=task_id,
        title=payload.title,
        description=payload.description or "",
        status=payload.status,
        priority=payload.priority,
        assignee=payload.assignee,
        due_date=payload.due_date,
        comments=comments,
        created_at=now,
        updated_at=now,
    )
    _tasks[task_id] = task
    _save_tasks()
    return task


def get_all_tasks(
    status: Optional[TaskStatus] = None,
    priority: Optional[TaskPriority] = None,
    overdue: Optional[bool] = None,
) -> list[TaskResponse]:
    """Return all tasks, optionally narrowed by filters.

    Filters are applied sequentially and combined with logical AND: a task
    must satisfy every filter that was supplied (filters left as ``None``
    are not applied).

    Args:
        status (TaskStatus | None): Keep only tasks with this exact status.
        priority (TaskPriority | None): Keep only tasks with this exact
            priority.
        overdue (bool | None): Keep only tasks whose ``compute_overdue``
            result matches this value.

    Returns:
        list[TaskResponse]: The matching tasks, in the same order as
            stored (insertion order of the in-memory dict).
    """
    tasks = list(_tasks.values())
    if status is not None:
        tasks = [task for task in tasks if task.status == status]
    if priority is not None:
        tasks = [task for task in tasks if task.priority == priority]
    if overdue is not None:
        tasks = [task for task in tasks if compute_overdue(task) == overdue]
    return tasks


def get_task_by_id(task_id: str) -> Optional[TaskResponse]:
    """Look up a single task by id.

    Args:
        task_id (str): The task's id.

    Returns:
        Optional[TaskResponse]: The task, or None if no task with
            ``task_id`` exists.
    """
    return _tasks.get(task_id)


def update_task(task_id: str, payload: TaskUpdate) -> Optional[TaskResponse]:
    """Apply a partial update to an existing task and persist it.

    Only fields explicitly set on ``payload`` (``exclude_unset=True``) are
    applied; fields omitted from the request are left untouched.

    Args:
        task_id (str): The task's id.
        payload (TaskUpdate): The fields to update.

    Returns:
        Optional[TaskResponse]: The updated task, or None if no task with
            ``task_id`` exists.

    Note: If ``payload`` has no fields set (nothing to update), this
    returns the existing task as-is without bumping ``updated_at`` or
    calling ``_save_tasks()``. This silent no-op is intended behavior.
    """
    existing = _tasks.get(task_id)
    if existing is None:
        return None

    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return existing

    updated = existing.model_copy(update=updates)
    updated.updated_at = datetime.now(timezone.utc)
    _tasks[task_id] = updated
    _save_tasks()
    return updated


def delete_task(task_id: str) -> bool:
    """Delete a task by id and persist the change.

    Args:
        task_id (str): The task's id.

    Returns:
        bool: True if a task was found and deleted; False if no task with
            ``task_id`` existed.
    """
    if task_id in _tasks:
        del _tasks[task_id]
        _save_tasks()
        return True
    return False


def add_comment(task_id: str, payload: CommentCreate) -> Optional[TaskResponse]:
    """Append a comment to a task and persist the change.

    The new comment's id is one greater than the task's current highest
    comment id (or 1 if it has none yet), so ids stay unique and increasing
    within a task even after earlier comments are deleted.

    Args:
        task_id (str): The task's id.
        payload (CommentCreate): The comment to add.

    Returns:
        Optional[TaskResponse]: The updated task, or None if no task with
            ``task_id`` exists.
    """
    task = _tasks.get(task_id)
    if task is None:
        return None

    next_id = max((comment.id for comment in task.comments), default=0) + 1
    new_comment = Comment(id=next_id, text=payload.text, created_at=datetime.now(timezone.utc))
    updated = task.model_copy(update={"comments": [*task.comments, new_comment]})
    updated.updated_at = datetime.now(timezone.utc)
    _tasks[task_id] = updated
    _save_tasks()
    return updated


def delete_comment(task_id: str, comment_id: int) -> Optional[TaskResponse]:
    """Remove a comment from a task and persist the change.

    Args:
        task_id (str): The task's id.
        comment_id (int): The id of the comment to remove.

    Returns:
        Optional[TaskResponse]: The updated task with the comment removed.
            Returns None both when no task with ``task_id`` exists and
            when the task exists but has no comment with ``comment_id`` —
            callers can't tell the two cases apart from this return value
            alone (the route handler in main.py checks task existence
            separately beforehand to disambiguate).
    """
    task = _tasks.get(task_id)
    if task is None:
        return None

    if not any(comment.id == comment_id for comment in task.comments):
        return None

    remaining = [comment for comment in task.comments if comment.id != comment_id]
    updated = task.model_copy(update={"comments": remaining})
    updated.updated_at = datetime.now(timezone.utc)
    _tasks[task_id] = updated
    _save_tasks()
    return updated


def _reset() -> None:
    _tasks.clear()
    _save_tasks()
