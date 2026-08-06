from datetime import date

from fastapi import HTTPException, status

from app.models import TaskOut, TaskResponse, TaskStatus

VALID_TRANSITIONS: frozenset[tuple[TaskStatus, TaskStatus]] = frozenset({
    (TaskStatus.TODO, TaskStatus.IN_PROGRESS),
    (TaskStatus.IN_PROGRESS, TaskStatus.DONE),
})


def validate_status_transition(current: TaskStatus, new: TaskStatus) -> None:
    """Validate a requested task status change against the allowed workflow.

    Args:
        current (TaskStatus): The task's existing status.
        new (TaskStatus): The status being requested.

    Returns:
        None: Returns silently if the transition is allowed.

    Raises:
        HTTPException: 422 if ``(current, new)`` is not one of the pairs in
            ``VALID_TRANSITIONS`` (currently only ``ToDo->InProgress`` and
            ``InProgress->Done``). The response ``detail`` lists the
            allowed transitions.
    """
    if (current, new) not in VALID_TRANSITIONS:
        allowed = sorted({f"{f.value}->{t.value}" for f, t in VALID_TRANSITIONS})
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid status transition from {current.value} to {new.value}. Allowed transitions: {allowed}",
        )


def compute_overdue(task: TaskResponse) -> bool:
    """Compute whether a task counts as overdue.

    A task is overdue when it has a ``due_date`` in the past and its status
    is not ``Done``. This value is never persisted; it's recomputed from
    ``task`` on every call.

    Args:
        task (TaskResponse): The task to evaluate.

    Returns:
        bool: True if ``task.due_date`` is set, is earlier than today, and
            ``task.status`` is not ``TaskStatus.DONE``; False otherwise.
    """
    if task.due_date is None:
        return False
    if task.status == TaskStatus.DONE:
        return False
    return task.due_date < date.today()


def compute_comments_count(task: TaskResponse) -> int:
    """Count the comments attached to a task.

    Args:
        task (TaskResponse): The task to evaluate.

    Returns:
        int: The number of comments in ``task.comments``.
    """
    return len(task.comments)


def to_task_out(task: TaskResponse) -> TaskOut:
    """Convert a persisted task into its API response representation.

    Adds the response-only computed fields (``overdue``,
    ``comments_count``) on top of the persisted ``TaskResponse`` fields.

    Args:
        task (TaskResponse): The persisted task.

    Returns:
        TaskOut: ``task``'s fields plus ``overdue`` and ``comments_count``.
    """
    return TaskOut(
        **task.model_dump(),
        overdue=compute_overdue(task),
        comments_count=compute_comments_count(task),
    )
