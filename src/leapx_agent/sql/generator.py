from leapx_agent.config import Settings
from leapx_agent.llm.openai_compatible import OpenAICompatibleClient
from leapx_agent.semantic.models import SemanticMatch


class SqlGenerator:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.llm = OpenAICompatibleClient(settings)

    async def generate(self, question: str, match: SemanticMatch) -> str:
        if self._should_use_llm():
            sql = await self._generate_with_llm(question, match)
            if sql:
                return sql
        return self._template_sql(match)

    def fallback_sql(self, match: SemanticMatch) -> str:
        dataset = match.datasets[0] if match.datasets else None
        if dataset is None:
            return "SELECT 1 AS health_check LIMIT 1"
        return f"SELECT * FROM {dataset.table} LIMIT 20"

    def _should_use_llm(self) -> bool:
        return self.llm.is_configured_for_remote()

    async def _generate_with_llm(self, question: str, match: SemanticMatch) -> str | None:
        schema_hint = "\n".join(
            f"- {dataset.table} columns: {', '.join(dataset.columns)}" for dataset in match.datasets
        )
        metric_hint = "\n".join(
            f"- {metric.name}({metric.code}): {metric.formula}" for metric in match.metrics
        )
        prompt = (
            "你是整车制造数据 Agent 的 SQL 生成器。只生成 SELECT SQL，不要解释。\n"
            "必须使用给定数据集和字段，不要编造字段。\n"
            f"数据集:\n{schema_hint}\n"
            f"指标:\n{metric_hint}\n"
            f"问题: {question}\n"
        )
        content = await self.llm.chat(model=self.settings.llm_sql_model, prompt=prompt, temperature=0)
        return _strip_fences(content) if content else None

    def _template_sql(self, match: SemanticMatch) -> str:
        dataset = match.datasets[0] if match.datasets else None
        if dataset is None:
            return "SELECT 1 AS health_check LIMIT 1"

        metric = match.metrics[0] if match.metrics else None
        if metric is None:
            return f"SELECT * FROM {dataset.table} LIMIT 50"

        return (
            f"SELECT {dataset.time_column}, {metric.formula} AS {metric.code} "
            f"FROM {dataset.table} "
            f"GROUP BY {dataset.time_column} "
            f"ORDER BY {dataset.time_column} DESC "
            "LIMIT 50"
        )


def _strip_fences(content: str) -> str:
    text = content.strip()
    if text.startswith("```"):
        lines = [line for line in text.splitlines() if not line.strip().startswith("```")]
        return "\n".join(lines).strip()
    return text
