from typing import Any

from leapx_agent.models import ToolTrace
from leapx_agent.tools.base import AgentTool, ToolResult


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, AgentTool] = {}

    def register(self, tool: AgentTool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"Tool already registered: {tool.name}")
        self._tools[tool.name] = tool

    def schemas(self) -> list[dict[str, Any]]:
        return [tool.schema() for tool in self._tools.values()]

    async def dispatch(self, name: str, args: dict[str, Any]) -> tuple[ToolResult, ToolTrace]:
        tool = self._tools.get(name)
        if tool is None:
            result = ToolResult(ok=False, error=f"Unknown tool: {name}", retryable=False)
        else:
            try:
                result = await tool.run(args)
            except Exception as exc:
                result = ToolResult(ok=False, error=str(exc), retryable=True)

        trace = ToolTrace(
            name=name,
            status="ok" if result.ok else "failed",
            input=args,
            output=result.data,
            error=result.error,
        )
        return result, trace

