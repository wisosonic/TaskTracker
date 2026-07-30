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
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/health")
def health_check() -> dict:
    return {
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/tasks", response_model=TaskOut, status_code=status.HTTP_201_CREATED, tags=["tasks"])
def create_task(payload: TaskCreate) -> TaskOut:
    task = storage.add_task(payload)
    return to_task_out(task)


@app.get("/tasks", response_model=list[TaskOut], tags=["tasks"])
def list_tasks(
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    overdue: bool | None = None,
) -> list[TaskOut]:
    tasks = storage.get_all_tasks(status=status, priority=priority, overdue=overdue)
    return [to_task_out(task) for task in tasks]


@app.get("/tasks/{task_id}", response_model=TaskOut, tags=["tasks"])
def get_task(task_id: str) -> TaskOut:
    task = storage.get_task_by_id(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail=f"Task with id {task_id} not found")
    return to_task_out(task)


@app.patch("/tasks/{task_id}", response_model=TaskOut, tags=["tasks"])
def update_task(task_id: str, payload: TaskUpdate) -> TaskOut:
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
    existing = storage.get_task_by_id(task_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"Task with id {task_id} not found")

    updated = storage.add_comment(task_id, payload)
    return to_task_out(updated)


@app.delete("/tasks/{task_id}/comments/{comment_id}", response_model=TaskOut, tags=["comments"])
def delete_comment(task_id: str, comment_id: int) -> TaskOut:
    existing = storage.get_task_by_id(task_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"Task with id {task_id} not found")

    updated = storage.delete_comment(task_id, comment_id)
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Comment with id {comment_id} not found")
    return to_task_out(updated)
