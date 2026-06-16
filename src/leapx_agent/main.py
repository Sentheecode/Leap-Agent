from fastapi import FastAPI
from fastapi.responses import StreamingResponse

from leapx_agent.agent.harness import AgentHarness
from leapx_agent.config import get_settings
from leapx_agent.feedback.store import FeedbackStore
from leapx_agent.loop.replay import ReplayDatasetBuilder
from leapx_agent.models import ChatRequest, ChatResponse, FeedbackRequest, ReplayCase
from leapx_agent.policy.models import RuntimePolicy
from leapx_agent.policy.repository import PolicyRepository
from leapx_agent.semantic.repository import SemanticRepository
from leapx_agent.sql.executor import SqlExecutor
from leapx_agent.sql.generator import SqlGenerator
from leapx_agent.sql.guard import SqlGuard


def create_app() -> FastAPI:
    settings = get_settings()
    semantic = SemanticRepository.load(settings.semantic_dir)
    policy = PolicyRepository.load(settings.model_policy_path)
    feedback = FeedbackStore(settings.feedback_dir)
    harness = AgentHarness(
        semantic=semantic,
        sql_generator=SqlGenerator(settings),
        sql_guard=SqlGuard(semantic=semantic, max_rows=settings.sql_max_rows),
        sql_executor=SqlExecutor(settings),
        feedback=feedback,
    )

    app = FastAPI(title=settings.app_name)

    @app.get("/health")
    def health() -> dict[str, str | int]:
        return {
            "status": "ok",
            "metrics": len(semantic.metrics),
            "datasets": len(semantic.datasets),
            "dry_run": int(settings.sql_dry_run),
            "policy_models": len(policy.models),
        }

    @app.get("/v1/runtime/policy", response_model=RuntimePolicy)
    def runtime_policy() -> RuntimePolicy:
        return policy

    @app.post("/v1/chat", response_model=ChatResponse)
    async def chat(request: ChatRequest) -> ChatResponse:
        return await harness.run(request)

    @app.post("/v1/chat/stream")
    async def chat_stream(request: ChatRequest) -> StreamingResponse:
        async def events():
            yield 'event: thinking\ndata: {"message":"routing"}\n\n'
            response = await harness.run(request)
            for trace in response.tool_traces:
                yield f"event: tool_result\ndata: {trace.model_dump_json()}\n\n"
            yield f"event: done\ndata: {response.model_dump_json()}\n\n"

        return StreamingResponse(events(), media_type="text/event-stream")

    @app.post("/v1/feedback")
    def feedback_endpoint(request: FeedbackRequest) -> dict[str, str]:
        feedback.append_feedback(request)
        return {"status": "recorded"}

    @app.get("/v1/replay/failed", response_model=list[ReplayCase])
    def failed_replay_cases() -> list[ReplayCase]:
        builder = ReplayDatasetBuilder(settings.feedback_dir)
        return [ReplayCase(**case) for case in builder.failed_cases()]

    return app


app = create_app()
