from typing import Any

from leapx_agent.semantic.repository import SemanticRepository
from leapx_agent.sql.executor import SqlExecutor
from leapx_agent.sql.generator import SqlGenerator
from leapx_agent.sql.guard import SqlGuard
from leapx_agent.tools.base import AgentTool, ToolResult


class SemanticMatchTool(AgentTool):
    name = "semantic_match"
    description = "Match a manufacturing question to metrics, dimensions, and datasets."

    def __init__(self, semantic: SemanticRepository) -> None:
        self.semantic = semantic

    async def run(self, args: dict[str, Any]) -> ToolResult:
        match = self.semantic.match(str(args.get("question", "")))
        return ToolResult(
            ok=True,
            data={
                "match": match.model_dump(mode="json"),
                "metrics": [metric.name for metric in match.metrics],
                "datasets": [dataset.table for dataset in match.datasets],
            },
        )


class SqlGenerateTool(AgentTool):
    name = "sql_generate"
    description = "Generate SELECT SQL from a manufacturing question and semantic match."

    def __init__(self, generator: SqlGenerator, semantic: SemanticRepository) -> None:
        self.generator = generator
        self.semantic = semantic

    async def run(self, args: dict[str, Any]) -> ToolResult:
        question = str(args.get("question", ""))
        match = self.semantic.match(question)
        sql = await self.generator.generate(question=question, match=match)
        return ToolResult(ok=True, data={"sql": sql})


class SqlGuardTool(AgentTool):
    name = "sql_guard"
    description = "Validate SQL against whitelist, permissions, and row limits."

    def __init__(self, guard: SqlGuard) -> None:
        self.guard = guard

    async def run(self, args: dict[str, Any]) -> ToolResult:
        result = self.guard.validate(sql=str(args.get("sql", "")), role=str(args.get("role", "viewer")))
        return ToolResult(
            ok=result.allowed,
            data={"sql": result.sql, "reasons": result.reasons},
            error=None if result.allowed else "; ".join(result.reasons),
            retryable=not result.allowed,
        )


class SqlExecuteTool(AgentTool):
    name = "sql_execute"
    description = "Execute guarded SQL through Doris/MySQL or dry-run mode."

    def __init__(self, executor: SqlExecutor) -> None:
        self.executor = executor

    async def run(self, args: dict[str, Any]) -> ToolResult:
        result = self.executor.execute(str(args.get("sql", "")))
        return ToolResult(
            ok=result.ok,
            data={"rows": result.rows, "dry_run": result.dry_run},
            error=result.error,
            retryable=not result.ok,
        )

