import json
from pathlib import Path
from typing import Any


class ReplayDatasetBuilder:
    """Build eval cases from failed traces and negative feedback."""

    def __init__(self, feedback_dir: Path) -> None:
        self.feedback_dir = feedback_dir

    def failed_cases(self) -> list[dict[str, Any]]:
        trace_path = self.feedback_dir / "traces.jsonl"
        if not trace_path.exists():
            return []
        cases: list[dict[str, Any]] = []
        for line in trace_path.read_text(encoding="utf-8").splitlines():
            payload = json.loads(line)
            response = payload.get("response", {})
            traces = response.get("tool_traces", [])
            if response.get("fallback_used") or any(trace.get("status") == "failed" for trace in traces):
                cases.append(
                    {
                        "trace_id": response.get("trace_id"),
                        "question": payload.get("request", {}).get("question"),
                        "intent": response.get("intent"),
                        "sql": response.get("sql"),
                        "failure": [trace for trace in traces if trace.get("status") == "failed"],
                    }
                )
        return cases

