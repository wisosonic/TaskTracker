from datetime import date

from fastapi import HTTPException, status

from app.models import TaskOut, TaskResponse, TaskStatus

VALID_TRANSITIONS: frozenset[tuple[TaskStatus, TaskStatus]] = frozenset({
    (TaskStatus.TODO, TaskStatus.IN_PROGRESS),
    (TaskStatus.IN_PROGRESS, TaskStatus.DONE),
})


def validate_status_transition(current: TaskStatus, new: TaskStatus) -> None:
    if (current, new) not in VALID_TRANSITIONS:
        allowed = sorted({f"{f.value}->{t.value}" for f, t in VALID_TRANSITIONS})
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid status transition from {current.value} to {new.value}. Allowed transitions: {allowed}",
        )


def compute_overdue(task: TaskResponse) -> bool:
    if task.due_date is None:
        return False
    if task.status == TaskStatus.DONE:
        return False
    return task.due_date < date.today()


def compute_comments_count(task: TaskResponse) -> int:
    return len(task.comments)


def to_task_out(task: TaskResponse) -> TaskOut:
    return TaskOut(
        **task.model_dump(),
        overdue=compute_overdue(task),
        comments_count=compute_comments_count(task),
    )
