import logging
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import storage
from app.business_rules import to_task_out, validate_status_transition
from app.models import CommentCreate, TaskCreate, TaskOut, TaskPriority, TaskStatus, TaskUpdate

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("task_tracker")

app = FastAPI(
    title="Task Tracker API",
    description="A learning project for building a REST API with FastAPI.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle any exception not caught by a more specific handler.

    Registered globally via ``@app.exception_handler(Exception)``. FastAPI
    resolves exception handlers by the most specific matching type, so
    ``HTTPException`` raised inside a route (e.g. the 404s below) is caught
    by FastAPI's built-in handler and never reaches this one. This handler
    only fires for genuinely unexpected errors, logs them server-side, and
    returns a generic body so internals are never leaked to the client.

    Args:
        request (Request): The incoming request during which the exception
            was raised.
        exc (Exception): The unhandled exception instance.

    Returns:
        JSONResponse: Status code 500 with body
            ``{"detail": "Internal server error"}``.
    """
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/health")
def health_check() -> dict:
    """Report service liveness and the current server time.

    Route:
        GET /health

    Returns:
        dict: ``{"status": "ok", "timestamp": <ISO 8601 UTC datetime>}``.

    Example:
        ``curl http://localhost:8000/health``
    """
    return {
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/tasks", response_model=TaskOut, status_code=status.HTTP_201_CREATED, tags=["tasks"])
def create_task(payload: TaskCreate) -> TaskOut:
    """Create a new task.

    Route:
        POST /tasks

    Args:
        payload (TaskCreate): Task fields to create. ``title`` is required
            (validated non-blank, trimmed, max 200 chars by
            ``TaskCreate.validate_title``); ``description``, ``status``,
            ``priority``, ``assignee``, ``due_date``, and initial
            ``comments`` are optional and fall back to their model
            defaults. Unknown fields are rejected (``extra="forbid"``).

    Returns:
        TaskOut: The newly created task, including the computed
            ``overdue`` and ``comments_count`` fields.

    Raises:
        None directly — FastAPI returns 422 automatically, before this
        function runs, if ``payload`` fails ``TaskCreate`` validation.

    Example:
        ``curl -X POST /tasks -H "Content-Type: application/json" \\
        -d '{"title": "Buy milk"}'``
    """
    task = storage.add_task(payload)
    return to_task_out(task)


@app.get("/tasks", response_model=list[TaskOut], tags=["tasks"])
def list_tasks(
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    overdue: bool | None = None,
) -> list[TaskOut]:
    """List tasks, optionally filtered by status, priority, and/or overdue.

    Route:
        GET /tasks

    Filters are combined with logical AND: a task must match every filter
    that was supplied (see ``storage.get_all_tasks``); omitted filters are
    not applied.

    Args:
        status (TaskStatus | None): If given, keep only tasks with this
            exact status.
        priority (TaskPriority | None): If given, keep only tasks with this
            exact priority.
        overdue (bool | None): If given, keep only tasks whose computed
            ``overdue`` flag matches this value.

    Returns:
        list[TaskOut]: Matching tasks (empty list if none match).

    Example:
        ``curl "http://localhost:8000/tasks?status=ToDo&overdue=true"``
    """
    tasks = storage.get_all_tasks(status=status, priority=priority, overdue=overdue)
    return [to_task_out(task) for task in tasks]


@app.get("/tasks/{task_id}", response_model=TaskOut, tags=["tasks"])
def get_task(task_id: str) -> TaskOut:
    """Fetch a single task by id.

    Route:
        GET /tasks/{task_id}

    Args:
        task_id (str): The task's id.

    Returns:
        TaskOut: The matching task.

    Raises:
        HTTPException: 404 if no task with ``task_id`` exists.
    """
    task = storage.get_task_by_id(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail=f"Task with id {task_id} not found")
    return to_task_out(task)


@app.patch("/tasks/{task_id}", response_model=TaskOut, tags=["tasks"])
def update_task(task_id: str, payload: TaskUpdate) -> TaskOut:
    """Partially update a task.

    Route:
        PATCH /tasks/{task_id}

    Only fields explicitly set on ``payload`` are applied; fields omitted
    from the request body are left unchanged. If ``payload.status`` is
    set, the requested transition is checked against
    ``business_rules.VALID_TRANSITIONS`` before anything is persisted.

    Args:
        task_id (str): The task's id.
        payload (TaskUpdate): Fields to update. ``title``, ``description``,
            ``status``, and ``priority`` reject an explicit ``null``
            (enforced by ``TaskUpdate``'s field validators, surfaced as a
            422 before this function runs); ``assignee`` and ``due_date``
            may be set to ``null`` to clear them.

    Returns:
        TaskOut: The updated task.

    Raises:
        HTTPException: 404 if no task with ``task_id`` exists.
        HTTPException: 422 if ``payload.status`` is set and the transition
            from the task's current status is not in
            ``business_rules.VALID_TRANSITIONS``.

    Note: If ``payload`` has no fields set at all (an empty JSON body),
    ``storage.update_task`` returns the existing task unchanged without
    bumping ``updated_at`` or rewriting the data file. Confirmed intended:
    an empty PATCH is a no-op, not an error.
    """
    if payload.status is not None:
        existing = storage.get_task_by_id(task_id)
        if existing is None:
            raise HTTPException(status_code=404, detail=f"Task with id {task_id} not found")
        validate_status_transition(existing.status, payload.status)

    task = storage.update_task(task_id, payload)
    if task is None:
        raise HTTPException(status_code=404, detail=f"Task with id {task_id} not found")
    return to_task_out(task)


@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["tasks"])
def delete_task(task_id: str) -> None:
    """Delete a task.

    Route:
        DELETE /tasks/{task_id}

    Args:
        task_id (str): The task's id.

    Returns:
        None: On success, responds with 204 No Content.

    Raises:
        HTTPException: 404 if no task with ``task_id`` exists.
    """
    deleted = storage.delete_task(task_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Task with id {task_id} not found")


@app.post(
    "/tasks/{task_id}/comments",
    response_model=TaskOut,
    status_code=status.HTTP_201_CREATED,
    tags=["comments"],
)
def add_comment(task_id: str, payload: CommentCreate) -> TaskOut:
    """Add a comment to a task.

    Route:
        POST /tasks/{task_id}/comments

    Args:
        task_id (str): The task's id.
        payload (CommentCreate): Comment payload; ``text`` is required
            (validated non-blank, trimmed, by
            ``CommentCreate.validate_text``).

    Returns:
        TaskOut: The task with the new comment appended.

    Raises:
        HTTPException: 404 if no task with ``task_id`` exists.
    """
    existing = storage.get_task_by_id(task_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"Task with id {task_id} not found")

    updated = storage.add_comment(task_id, payload)
    return to_task_out(updated)


@app.delete("/tasks/{task_id}/comments/{comment_id}", response_model=TaskOut, tags=["comments"])
def delete_comment(task_id: str, comment_id: int) -> TaskOut:
    """Delete a comment from a task.

    Route:
        DELETE /tasks/{task_id}/comments/{comment_id}

    Args:
        task_id (str): The task's id.
        comment_id (int): The comment's id (task-scoped, not globally
            unique).

    Returns:
        TaskOut: The task with the comment removed. Responds with 200 (not
            204) since, unlike ``DELETE /tasks/{task_id}``, this route has
            no ``status_code`` override and returns a body.

    Raises:
        HTTPException: 404 if no task with ``task_id`` exists, or if the
            task exists but has no comment with ``comment_id``.
    """
    existing = storage.get_task_by_id(task_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"Task with id {task_id} not found")

    updated = storage.delete_comment(task_id, comment_id)
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Comment with id {comment_id} not found")
    return to_task_out(updated)
