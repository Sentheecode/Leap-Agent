from dataclasses import dataclass
from typing import Any

from sqlalchemy import create_engine, text

from leapx_agent.config import Settings


@dataclass
class ExecutionResult:
    ok: bool
    rows: list[dict[str, Any]]
    dry_run: bool
    error: str | None = None


class SqlExecutor:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def execute(self, sql: str) -> ExecutionResult:
        if self.settings.sql_dry_run:
            return ExecutionResult(ok=True, rows=[{"dry_run_sql": sql}], dry_run=True)

        try:
            engine = create_engine(
                self.settings.mysql_dsn,
                pool_pre_ping=True,
                connect_args={"connect_timeout": self.settings.sql_timeout_seconds},
            )
            with engine.connect() as connection:
                result = connection.execute(text(sql))
                rows = [dict(row._mapping) for row in result.fetchmany(self.settings.sql_max_rows)]
            return ExecutionResult(ok=True, rows=rows, dry_run=False)
        except Exception as exc:
            return ExecutionResult(ok=False, rows=[], dry_run=False, error=str(exc))

