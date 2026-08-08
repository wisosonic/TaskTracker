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
        """Reject blank comment text.

        Args:
            value (str): The raw ``text`` field value.

        Returns:
            str: ``value`` stripped of leading/trailing whitespace.

        Raises:
            ValueError: If ``value`` is empty after stripping.
        """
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
        """Reject a blank or overlong task title.

        Args:
            value (str): The raw ``title`` field value.

        Returns:
            str: ``value`` stripped of leading/trailing whitespace.

        Raises:
            ValueError: If ``value`` is empty after stripping, or longer
                than 200 characters.
        """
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
        """Reject an explicit null, blank, or overlong title on PATCH.

        Args:
            value (Optional[str]): The raw ``title`` field value, or None
                if the request explicitly set it to null.

        Returns:
            str: ``value`` stripped of leading/trailing whitespace.

        Raises:
            ValueError: If ``value`` is None, empty after stripping, or
                longer than 200 characters.
        """
        if value is None:
            raise ValueError("Title is required and cannot be blank")
        return _validate_title(value)

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: Optional[str]) -> str:
        """Reject an explicit null description on PATCH.

        Args:
            value (Optional[str]): The raw ``description`` field value, or
                None if the request explicitly set it to null.

        Returns:
            str: ``value`` unchanged.

        Raises:
            ValueError: If ``value`` is None.
        """
        if value is None:
            raise ValueError("Description cannot be set to null")
        return value

    @field_validator("status")
    @classmethod
    def validate_status_not_null(cls, value: Optional[TaskStatus]) -> TaskStatus:
        """Reject an explicit null status on PATCH.

        Args:
            value (Optional[TaskStatus]): The raw ``status`` field value,
                or None if the request explicitly set it to null.

        Returns:
            TaskStatus: ``value`` unchanged.

        Raises:
            ValueError: If ``value`` is None.
        """
        if value is None:
            raise ValueError("Status cannot be set to null")
        return value

    @field_validator("priority")
    @classmethod
    def validate_priority_not_null(cls, value: Optional[TaskPriority]) -> TaskPriority:
        """Reject an explicit null priority on PATCH.

        Args:
            value (Optional[TaskPriority]): The raw ``priority`` field
                value, or None if the request explicitly set it to null.

        Returns:
            TaskPriority: ``value`` unchanged.

        Raises:
            ValueError: If ``value`` is None.
        """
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
