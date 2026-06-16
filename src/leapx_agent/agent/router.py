from leapx_agent.models import Intent


class IntentRouter:
    """Small deterministic router. Replace with model routing after evals are stable."""

    def route(self, question: str) -> Intent:
        text = question.lower()
        if any(word in text for word in ["日报", "周报", "汇报", "总结"]):
            return "report"
        if any(word in text for word in ["为什么", "原因", "根因", "异常", "升高", "下降", "波动"]):
            return "diagnosis"
        if any(word in text for word in ["建议", "怎么办", "改善", "排查", "知识库"]):
            return "knowledge_advice"
        if any(word in text for word in ["sql", "查询语句", "select"]):
            return "sql_query"
        return "metric_query"

