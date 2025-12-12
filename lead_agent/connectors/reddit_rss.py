from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List

import feedparser

from lead_agent.connectors.base import Connector, LeadSignal

logger = logging.getLogger(__name__)


class RedditRSSConnector(Connector):
    platform = "reddit"

    def __init__(self, config: Dict[str, Any]):
        lookback = config.get("lookback_hours", 48)
        super().__init__(config, lookback_hours=lookback)

    def fetch_recent(self) -> List[LeadSignal]:
        feeds = self.config.get("feeds", [])
        cutoff = self.cutoff()
        signals: List[LeadSignal] = []
        for feed_url in feeds:
            parsed = feedparser.parse(feed_url)
            if parsed.bozo:
                logger.error("Failed to parse RSS feed %s", feed_url)
                continue
            for entry in parsed.entries:
                published = _entry_datetime(entry)
                if not published or published < cutoff:
                    continue
                signals.append(
                    LeadSignal(
                        platform=self.platform,
                        external_id=entry.id,
                        author=getattr(entry, "author", None),
                        content=entry.title + "\n" + getattr(entry, "summary", ""),
                        url=entry.link,
                        posted_at=published,
                        metadata={"feed": feed_url},
                    )
                )
        return signals


def _entry_datetime(entry) -> datetime:
    if hasattr(entry, "published_parsed") and entry.published_parsed:
        return datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
    return datetime.now(timezone.utc)


