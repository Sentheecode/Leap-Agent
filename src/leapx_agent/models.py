from datetime import UTC, datetime
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


Intent = Literal["metric_query", "sql_query", "knowledge_advice", "diagnosis", "report"]


class ChatRequest(BaseModel):
    question: str = Field(min_length=1)
    user_id: str = "anonymous"
    role: str = "viewer"
    session_id: str | None = None
    context: dict[str, Any] = Field(default_factory=dict)


class ChartSpec(BaseModel):
    type: Literal["table", "line", "bar", "pie", "kpi"] = "table"
    title: str
    x: str | None = None
    y: str | None = None
    series: str | None = None


class ToolTrace(BaseModel):
    name: str
    status: Literal["ok", "failed", "skipped"]
    input: dict[str, Any] = Field(default_factory=dict)
    output: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None


class ChatResponse(BaseModel):
    trace_id: str = Field(default_factory=lambda: uuid4().hex)
    intent: Intent
    answer: str
    sql: str | None = None
    rows: list[dict[str, Any]] = Field(default_factory=list)
    chart: ChartSpec | None = None
    fallback_used: bool = False
    tool_traces: list[ToolTrace] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class FeedbackRequest(BaseModel):
    trace_id: str
    user_id: str = "anonymous"
    rating: Literal["up", "down"]
    reason: str | None = None
    corrected_question: str | None = None
    expected_answer: str | None = None


class ReplayCase(BaseModel):
    trace_id: str | None = None
    question: str | None = None
    intent: str | None = None
    sql: str | None = None
    failure: list[dict[str, Any]] = Field(default_factory=list)
