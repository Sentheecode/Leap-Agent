import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from leapx_agent.models import ChatRequest, ChatResponse, FeedbackRequest


class FeedbackStore:
    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self.directory.mkdir(parents=True, exist_ok=True)

    def append_trace(self, request: ChatRequest, response: ChatResponse) -> None:
        self._append(
            "traces.jsonl",
            {
                "kind": "trace",
                "created_at": datetime.now(UTC).isoformat(),
                "request": request,
                "response": response,
            },
        )

    def append_feedback(self, feedback: FeedbackRequest) -> None:
        self._append(
            "feedback.jsonl",
            {
                "kind": "feedback",
                "created_at": datetime.now(UTC).isoformat(),
                "feedback": feedback,
            },
        )

    def _append(self, filename: str, payload: dict[str, Any]) -> None:
        path = self.directory / filename
        with path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(_jsonable(payload), ensure_ascii=False) + "\n")


def _jsonable(value: Any) -> Any:
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if isinstance(value, dict):
        return {key: _jsonable(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_jsonable(item) for item in value]
    return value
