from pathlib import Path

import yaml

from leapx_agent.policy.models import RuntimePolicy


class PolicyRepository:
    @classmethod
    def load(cls, path: Path) -> RuntimePolicy:
        if not path.exists():
            return RuntimePolicy()
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return RuntimePolicy(**data)

