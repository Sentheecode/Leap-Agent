from pathlib import Path

from leapx_agent.policy.repository import PolicyRepository


def test_policy_loads_model_and_tool_routes() -> None:
    policy = PolicyRepository.load(Path("config/model_policy.yaml"))

    assert policy.models["sql_generator"].model == "xiyansql-14b"
    assert "sql_guard" in policy.tool_routes["metric_query"].tools
    assert "no raw VIN" in policy.models["external_large_model"].data_policy

