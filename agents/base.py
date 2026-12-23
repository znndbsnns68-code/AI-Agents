"""Small, provider-independent contracts shared by all agents."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class AgentDefinition:
    """Configuration for an agent shown in the Hub."""

    agent_id: str
    name: str
    role: str
    description: str
    instructions: str
    icon: str = "🤖"
    enabled: bool = True
    is_custom: bool = False


@dataclass
class AgentResult:
    """Normalized result returned by an agent executor."""

    agent_id: str
    status: str
    content: str
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    @property
    def succeeded(self) -> bool:
        return self.status == "success"
