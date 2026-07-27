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
    tasks = list(_tasks.values())
    if status is not None:
        tasks = [task for task in tasks if task.status == status]
    if priority is not None:
        tasks = [task for task in tasks if task.priority == priority]
    if overdue is not None:
        tasks = [task for task in tasks if compute_overdue(task) == overdue]
    return tasks


def get_task_by_id(task_id: str) -> Optional[TaskResponse]:
    return _tasks.get(task_id)


def update_task(task_id: str, payload: TaskUpdate) -> Optional[TaskResponse]:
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
    if task_id in _tasks:
        del _tasks[task_id]
        _save_tasks()
        return True
    return False


def add_comment(task_id: str, payload: CommentCreate) -> Optional[TaskResponse]:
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
