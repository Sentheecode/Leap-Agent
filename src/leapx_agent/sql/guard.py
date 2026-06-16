from dataclasses import dataclass

import sqlglot
from sqlglot import exp

from leapx_agent.semantic.repository import SemanticRepository


@dataclass
class GuardResult:
    allowed: bool
    sql: str | None
    reasons: list[str]


class SqlGuard:
    def __init__(self, semantic: SemanticRepository, max_rows: int) -> None:
        self.semantic = semantic
        self.max_rows = max_rows

    def validate(self, sql: str, role: str) -> GuardResult:
        reasons: list[str] = []
        try:
            parsed = sqlglot.parse_one(sql, read="mysql")
        except Exception as exc:
            return GuardResult(False, None, [f"SQL parse failed: {exc}"])

        if not isinstance(parsed, exp.Select):
            reasons.append("Only SELECT statements are allowed")

        tables = {table.name.lower() for table in parsed.find_all(exp.Table)}
        unknown_tables = tables - self.semantic.allowed_tables()
        if unknown_tables:
            reasons.append(f"Tables are not whitelisted: {', '.join(sorted(unknown_tables))}")

        for table in tables:
            dataset = self.semantic.dataset_for_table(table)
            if dataset and role != "admin" and role not in dataset.allowed_roles:
                reasons.append(f"Role {role} cannot access table {table}")

        if parsed.args.get("limit") is None:
            parsed = parsed.limit(self.max_rows)
        else:
            limit = parsed.args["limit"]
            if isinstance(limit, exp.Limit):
                expression = limit.expression
                if isinstance(expression, exp.Literal) and int(expression.this) > self.max_rows:
                    parsed.set("limit", exp.Limit(expression=exp.Literal.number(self.max_rows)))

        if reasons:
            return GuardResult(False, None, reasons)
        return GuardResult(True, parsed.sql(dialect="mysql"), [])
