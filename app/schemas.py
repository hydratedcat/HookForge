"""
Pydantic schemas for request/response validation.
"""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, HttpUrl, Field


class TaskCreateRequest(BaseModel):
    """POST /api/v1/tasks request body."""

    text: str = Field(..., min_length=1, max_length=10_000)
    webhook_url: HttpUrl


class TaskCreateResponse(BaseModel):
    """202 Accepted response."""

    task_id: UUID
    status: str = "PENDING"
    message: str = "Task accepted and queued for processing"


class TaskStatusResponse(BaseModel):
    """GET /api/v1/tasks/{task_id} response."""

    model_config = {"from_attributes": True}

    id: UUID
    text_input: str
    webhook_url: str
    status: str
    result: dict | None = None
    retry_count: int
    last_error: str | None = None
    created_at: datetime
    updated_at: datetime


class HealthResponse(BaseModel):
    """GET /health response."""

    status: str = "ok"
