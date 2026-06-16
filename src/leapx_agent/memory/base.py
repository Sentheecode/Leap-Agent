from abc import ABC, abstractmethod


class MemoryProvider(ABC):
    """Pluggable memory interface inspired by agent lifecycle hooks."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name."""

    def initialize(self) -> None:
        """Prepare storage or connections."""

    def recall(self, query: str, *, scope: str = "project") -> str:
        """Return relevant memory text for a user turn."""
        return ""

    def write(self, content: str, *, scope: str = "project", kind: str = "note") -> None:
        """Persist a reusable memory item."""

    def shutdown(self) -> None:
        """Flush resources."""

