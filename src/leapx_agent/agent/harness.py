from leapx_agent.agent.router import IntentRouter
from leapx_agent.feedback.store import FeedbackStore
from leapx_agent.models import ChartSpec, ChatRequest, ChatResponse, ToolTrace
from leapx_agent.semantic.repository import SemanticRepository
from leapx_agent.sql.executor import SqlExecutor
from leapx_agent.sql.generator import SqlGenerator
from leapx_agent.sql.guard import SqlGuard
from leapx_agent.tools.registry import ToolRegistry
from leapx_agent.tools.sql_tools import SemanticMatchTool, SqlExecuteTool, SqlGenerateTool, SqlGuardTool


class AgentHarness:
    def __init__(
        self,
        semantic: SemanticRepository,
        sql_generator: SqlGenerator,
        sql_guard: SqlGuard,
        sql_executor: SqlExecutor,
        feedback: FeedbackStore,
    ) -> None:
        self.semantic = semantic
        self.sql_generator = sql_generator
        self.sql_guard = sql_guard
        self.sql_executor = sql_executor
        self.feedback = feedback
        self.router = IntentRouter()
        self.tools = ToolRegistry()
        self.tools.register(SemanticMatchTool(semantic))
        self.tools.register(SqlGenerateTool(sql_generator, semantic))
        self.tools.register(SqlGuardTool(sql_guard))
        self.tools.register(SqlExecuteTool(sql_executor))

    async def run(self, request: ChatRequest) -> ChatResponse:
        intent = self.router.route(request.question)
        traces: list[ToolTrace] = []

        if intent in {"metric_query", "sql_query", "diagnosis", "report"}:
            response = await self._run_sql_backed_flow(request, intent, traces)
        else:
            response = self._run_knowledge_flow(request, traces)

        self.feedback.append_trace(request, response)
        return response

    async def _run_sql_backed_flow(
        self, request: ChatRequest, intent: str, traces: list[ToolTrace]
    ) -> ChatResponse:
        match = self.semantic.match(request.question)
        _, semantic_trace = await self.tools.dispatch("semantic_match", {"question": request.question})
        traces.append(semantic_trace)

        sql_result, sql_trace = await self.tools.dispatch("sql_generate", {"question": request.question})
        traces.append(sql_trace)
        sql = str(sql_result.data.get("sql", ""))

        guard_tool_result, guard_trace = await self.tools.dispatch(
            "sql_guard", {"role": request.role, "sql": sql}
        )
        traces.append(guard_trace)

        guarded_sql = guard_tool_result.data.get("sql")
        if not guard_tool_result.ok or not guarded_sql:
            return ChatResponse(
                intent=intent,  # type: ignore[arg-type]
                answer="这个查询没有通过 SQL 安全校验。我已记录失败原因，建议补充语义层字段或改用已授权指标。",
                sql=sql,
                fallback_used=True,
                tool_traces=traces,
            )

        execution_result, execution_trace = await self.tools.dispatch(
            "sql_execute", {"sql": guarded_sql}
        )
        traces.append(execution_trace)

        if not execution_result.ok:
            fallback_sql = self.sql_generator.fallback_sql(match)
            traces.append(
                ToolTrace(
                    name="fallback_plan",
                    status="ok",
                    input={"failed_sql": guarded_sql},
                    output={"fallback_sql": fallback_sql},
                )
            )
            return ChatResponse(
                intent=intent,  # type: ignore[arg-type]
                answer="原始查询执行失败，我已生成替补查询方案。请先检查数据集连接、字段映射或权限配置。",
                sql=fallback_sql,
                fallback_used=True,
                tool_traces=traces,
            )

        rows = execution_result.data.get("rows", [])
        dry_run = bool(execution_result.data.get("dry_run", False))
        answer = self._summarize_answer(request.question, rows, dry_run)
        return ChatResponse(
            intent=intent,  # type: ignore[arg-type]
            answer=answer,
            sql=str(guarded_sql),
            rows=rows,
            chart=self._chart_for(match),
            tool_traces=traces,
        )

    def _run_knowledge_flow(
        self, request: ChatRequest, traces: list[ToolTrace]
    ) -> ChatResponse:
        match = self.semantic.match(request.question)
        traces.append(
            ToolTrace(
                name="knowledge_stub",
                status="ok",
                input={"question": request.question},
                output={"matched_metrics": [metric.name for metric in match.metrics]},
            )
        )
        return ChatResponse(
            intent="knowledge_advice",
            answer=(
                "建议先从语义层命中的指标、最近异常时间窗、车型/工位/班次三个维度排查。"
                "知识库 RAG 尚未接入，当前返回的是规则化建议骨架。"
            ),
            chart=None,
            tool_traces=traces,
        )

    def _summarize_answer(self, question: str, rows: list[dict], dry_run: bool) -> str:
        if dry_run:
            return "已生成并通过 SQL Guard 校验。当前为 dry-run 模式，未访问真实数据库。"
        if not rows:
            return "查询执行成功，但结果为空。建议检查时间范围、车型、工位或数据刷新状态。"
        return f"查询执行成功，共返回 {len(rows)} 行。前端可按返回的 chart spec 渲染结果。"

    def _chart_for(self, match) -> ChartSpec:
        if match.metrics:
            metric = match.metrics[0]
            return ChartSpec(type="line", title=f"{metric.name} 趋势", x="date", y=metric.code)
        return ChartSpec(type="table", title="查询结果")
