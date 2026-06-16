from pathlib import Path

from leapx_agent.semantic.repository import SemanticRepository


def test_match_dts_metric() -> None:
    semantic = SemanticRepository.load(Path("config/semantic"))

    match = semantic.match("昨天 DTS 超差率是多少")

    assert [metric.code for metric in match.metrics] == ["dts_oos_rate"]
    assert [dataset.code for dataset in match.datasets] == ["quality_dts_daily"]


def test_match_glue_metric() -> None:
    semantic = SemanticRepository.load(Path("config/semantic"))

    match = semantic.match("最近涂胶断点为什么升高")

    assert [metric.code for metric in match.metrics] == ["glue_break_rate"]

