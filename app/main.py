"""
FastAPI application — the user-facing ingestion and status API.

All endpoints are intentionally fast (< 100ms). Heavy LLM work is
delegated to Celery workers via Redis, keeping the HTTP layer responsive.
"""

from uuid import UUID

from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Event
from app.schemas import (
    TaskCreateRequest,
    TaskCreateResponse,
    TaskStatusResponse,
    HealthResponse,
)

app = FastAPI(
    title="HookForge",
    description="Async GenAI processing engine with webhook delivery",
    version="0.1.0",
)


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Liveness probe — returns 200 if the API process is up."""
    return HealthResponse()


# ---------------------------------------------------------------------------
# Task ingestion
# ---------------------------------------------------------------------------

@app.post(
    "/api/v1/tasks",
    response_model=TaskCreateResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def create_task(
    request: TaskCreateRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Accept a new GenAI processing task.

    1. Validate the request body (Pydantic).
    2. Persist an Event row with status=PENDING.
    3. Queue the task_id for background processing via Celery.
    4. Return 202 Accepted immediately — never wait for the LLM.
    """
    event = Event(
        text_input=request.text,
        webhook_url=str(request.webhook_url),
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)

    # Celery dispatch will be wired up in Phase 4.
    # For now the event sits in PENDING until the worker is ready.
    # process_task.delay(str(event.id))

    return TaskCreateResponse(task_id=event.id)


# ---------------------------------------------------------------------------
# Task status polling
# ---------------------------------------------------------------------------

@app.get("/api/v1/tasks/{task_id}", response_model=TaskStatusResponse)
async def get_task_status(
    task_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """
    Poll the current lifecycle status of a task.

    Clients should call this as a fallback if their webhook endpoint is
    temporarily unavailable — same dual-delivery pattern Stripe uses.
    """
    result = await db.execute(select(Event).where(Event.id == task_id))
    event = result.scalar_one_or_none()

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found",
        )

    return TaskStatusResponse.model_validate(event)


# ---------------------------------------------------------------------------
# Failed tasks listing
# ---------------------------------------------------------------------------

@app.get("/api/v1/tasks/failed", response_model=list[TaskStatusResponse])
async def list_failed_tasks(
    db: AsyncSession = Depends(get_db),
):
    """
    List all tasks that have exhausted retries and landed in FAILED status.

    Useful for ops dashboards and manual inspection of the dead-letter pool.
    """
    result = await db.execute(
        select(Event)
        .where(Event.status == "FAILED")
        .order_by(Event.updated_at.desc())
    )
    events = result.scalars().all()
    return [TaskStatusResponse.model_validate(e) for e in events]
