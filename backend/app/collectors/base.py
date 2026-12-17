from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional


@dataclass
class CollectedItem:
    external_id: str
    canonical_url: str
    title: str
    body: str
    author_handle: Optional[str] = None
    published_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class CollectorResult:
    items: list[CollectedItem] = field(default_factory=list)
    error: Optional[str] = None


class BaseSourceAdapter(ABC):
    source_type: str = "base"

    @abstractmethod
    def collect(self, config: dict[str, Any]) -> CollectorResult:
        """Fetch permitted public records according to source config."""
