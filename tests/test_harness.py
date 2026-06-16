from pathlib import Path

import pytest

from leapx_agent.agent.harness import AgentHarness
from leapx_agent.config import Settings
from leapx_agent.feedback.store import FeedbackStore
from leapx_agent.models import ChatRequest
from leapx_agent.semantic.repository import SemanticRepository
from leapx_agent.sql.executor import SqlExecutor
from leapx_agent.sql.generator import SqlGenerator
from leapx_agent.sql.guard import SqlGuard


@pytest.mark.asyncio
async def test_harness_metric_query_dry_run(tmp_path) -> None:
    settings = Settings(feedback_dir=tmp_path, sql_dry_run=True)
    semantic = SemanticRepository.load(Path("config/semantic"))
    harness = AgentHarness(
        semantic=semantic,
        sql_generator=SqlGenerator(settings),
        sql_guard=SqlGuard(semantic, max_rows=50),
        sql_executor=SqlExecutor(settings),
        feedback=FeedbackStore(tmp_path),
    )

    response = await harness.run(ChatRequest(question="昨天 DTS 超差率是多少", role="viewer"))

    assert response.intent == "metric_query"
    assert response.sql is not None
    assert response.rows[0]["dry_run_sql"] == response.sql
    assert (tmp_path / "traces.jsonl").exists()

