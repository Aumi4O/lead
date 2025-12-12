from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Iterable, List, Optional


@dataclass
class LeadSignal:
    platform: str
    external_id: str
    author: Optional[str]
    content: str
    url: Optional[str]
    posted_at: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "platform": self.platform,
            "external_id": self.external_id,
            "author": self.author,
            "content": self.content,
            "url": self.url,
            "posted_at": self.posted_at.isoformat(),
            "metadata": self.metadata,
        }


class ConnectorError(RuntimeError):
    pass


class Connector:
    platform = "base"

    def __init__(self, config: Dict[str, Any], lookback_hours: int = 72):
        self.config = config
        self.lookback_hours = lookback_hours

    def fetch_recent(self) -> List[LeadSignal]:
        raise NotImplementedError

    def cutoff(self) -> datetime:
        return datetime.now(timezone.utc) - timedelta(hours=self.lookback_hours)


logger = logging.getLogger(__name__)


def collate(connectors: Iterable[Connector]) -> List[LeadSignal]:
    signals: List[LeadSignal] = []
    for connector in connectors:
        try:
            signals.extend(connector.fetch_recent())
        except Exception as exc:  # noqa: BLE001
            logger.error("Connector %s failed: %s", connector.platform, exc)
    return signals

