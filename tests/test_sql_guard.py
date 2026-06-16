from pathlib import Path

from leapx_agent.semantic.repository import SemanticRepository
from leapx_agent.sql.guard import SqlGuard


def test_sql_guard_allows_whitelisted_select() -> None:
    semantic = SemanticRepository.load(Path("config/semantic"))
    guard = SqlGuard(semantic=semantic, max_rows=50)

    result = guard.validate(
        "SELECT date, SUM(oos_count) FROM ads_quality_dts_daily GROUP BY date",
        role="viewer",
    )

    assert result.allowed is True
    assert result.sql is not None
    assert "LIMIT 50" in result.sql


def test_sql_guard_rejects_unknown_table() -> None:
    semantic = SemanticRepository.load(Path("config/semantic"))
    guard = SqlGuard(semantic=semantic, max_rows=50)

    result = guard.validate("SELECT * FROM raw_secret_table", role="viewer")

    assert result.allowed is False
    assert "raw_secret_table" in result.reasons[0]


def test_sql_guard_rejects_role_without_permission() -> None:
    semantic = SemanticRepository.load(Path("config/semantic"))
    guard = SqlGuard(semantic=semantic, max_rows=50)

    result = guard.validate("SELECT * FROM ads_energy_daily", role="viewer")

    assert result.allowed is False
    assert "viewer" in result.reasons[0]

