from datetime import UTC, datetime
from pathlib import Path

from leapx_agent.memory.base import MemoryProvider


class ObsidianProjectMemory(MemoryProvider):
    def __init__(self, project_dir: Path) -> None:
        self.project_dir = project_dir

    @property
    def name(self) -> str:
        return "obsidian_project"

    def initialize(self) -> None:
        self.project_dir.mkdir(parents=True, exist_ok=True)

    def recall(self, query: str, *, scope: str = "project") -> str:
        candidates = [
            self.project_dir / "决策记录.md",
            self.project_dir / "问题记录.md",
            self.project_dir / "待确认事项.md",
        ]
        snippets: list[str] = []
        for path in candidates:
            if path.exists():
                text = path.read_text(encoding="utf-8")
                if any(token and token in text for token in query.split()):
                    snippets.append(f"## {path.name}\n{text[-2000:]}")
        return "\n\n".join(snippets)

    def write(self, content: str, *, scope: str = "project", kind: str = "note") -> None:
        path = self.project_dir / "agent-运行记忆.md"
        timestamp = datetime.now(UTC).isoformat()
        with path.open("a", encoding="utf-8") as file:
            file.write(f"\n## {timestamp} - {kind}\n\n{content}\n")
