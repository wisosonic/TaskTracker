from datetime import date, datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, field_validator


class TaskStatus(str, Enum):
    TODO = "ToDo"
    IN_PROGRESS = "InProgress"
    DONE = "Done"


class TaskPriority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


def _validate_title(value: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError("Title is required and cannot be blank")
    if len(stripped) > 200:
        raise ValueError("Title is required and cannot be blank")
    return stripped


def _validate_comment_text(value: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError("Comment text is required and cannot be blank")
    return stripped


class CommentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str

    @field_validator("text")
    @classmethod
    def validate_text(cls, value: str) -> str:
        return _validate_comment_text(value)


class Comment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: int
    text: str
    created_at: datetime


class TaskCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    description: Optional[str] = ""
    status: TaskStatus = TaskStatus.TODO
    priority: TaskPriority = TaskPriority.MEDIUM
    assignee: Optional[str] = None
    due_date: Optional[date] = None
    comments: list[CommentCreate] = []

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        return _validate_title(value)


class TaskUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    assignee: Optional[str] = None
    due_date: Optional[date] = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: Optional[str]) -> str:
        if value is None:
            raise ValueError("Title is required and cannot be blank")
        return _validate_title(value)

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: Optional[str]) -> str:
        if value is None:
            raise ValueError("Description cannot be set to null")
        return value

    @field_validator("status")
    @classmethod
    def validate_status_not_null(cls, value: Optional[TaskStatus]) -> TaskStatus:
        if value is None:
            raise ValueError("Status cannot be set to null")
        return value

    @field_validator("priority")
    @classmethod
    def validate_priority_not_null(cls, value: Optional[TaskPriority]) -> TaskPriority:
        if value is None:
            raise ValueError("Priority cannot be set to null")
        return value


class TaskResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    description: str
    status: TaskStatus
    priority: TaskPriority
    assignee: Optional[str]
    due_date: Optional[date] = None
    comments: list[Comment] = []
    created_at: datetime
    updated_at: datetime


class TaskOut(TaskResponse):
    overdue: bool
    comments_count: int
