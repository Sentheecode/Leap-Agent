import httpx

from leapx_agent.config import Settings


class OpenAICompatibleClient:
    """Thin client for vLLM/OpenAI-compatible services hosted on DGX."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def chat(self, *, model: str, prompt: str, temperature: float = 0) -> str | None:
        try:
            async with httpx.AsyncClient(timeout=self.settings.llm_timeout_seconds) as client:
                response = await client.post(
                    f"{self.settings.llm_base_url.rstrip('/')}/chat/completions",
                    headers={"Authorization": f"Bearer {self.settings.llm_api_key}"},
                    json={
                        "model": model,
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": temperature,
                    },
                )
                response.raise_for_status()
                return response.json()["choices"][0]["message"]["content"]
        except Exception:
            return None

    def is_configured_for_remote(self) -> bool:
        base_url = self.settings.llm_base_url
        return "127.0.0.1" not in base_url and "localhost" not in base_url

