from pydantic import BaseModel, Field


class ModelPolicy(BaseModel):
    provider: str
    model: str
    use_when: list[str] = Field(default_factory=list)
    fallback: str | None = None
    data_policy: list[str] = Field(default_factory=list)


class ToolRoutePolicy(BaseModel):
    tools: list[str] = Field(default_factory=list)
    fallback: list[str] = Field(default_factory=list)


class RuntimePolicy(BaseModel):
    models: dict[str, ModelPolicy] = Field(default_factory=dict)
    tool_routes: dict[str, ToolRoutePolicy] = Field(default_factory=dict)

