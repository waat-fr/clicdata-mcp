from pydantic import BaseModel


class DataflowRun(BaseModel):
    run_id: str | None = None
    started_at: str | None = None
    finished_at: str | None = None
    status: str | None = None  # success, error, running, pending
    error_message: str | None = None
    duration_seconds: float | None = None


class Dataflow(BaseModel):
    id: str
    name: str
    description: str | None = None
    enabled: bool | None = None
    recurrence: str | None = None   # Expression cron ou description lisible
    next_run: str | None = None
    last_run: DataflowRun | None = None
