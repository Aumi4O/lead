from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from atproto import Client, AtProtocolError
from dateutil import parser as date_parser

from lead_agent.connectors.base import Connector, LeadSignal
from lead_agent.utils.env import Settings

logger = logging.getLogger(__name__)


class BlueskyConnector(Connector):
    platform = "bluesky"

    def __init__(self, settings: Settings, config: Dict[str, Any]):
        lookback = config.get("lookback_hours", 48)
        super().__init__(config, lookback_hours=lookback)
        self.settings = settings
        if not settings.bsky_handle or not settings.bsky_password:
            logger.warning("Bluesky credentials missing; connector disabled.")
            self.client: Optional[Client] = None
        else:
            self.client = Client()
            try:
                self.client.login(settings.bsky_handle, settings.bsky_password)
            except AtProtocolError as exc:  # noqa: BLE001
                logger.error("Failed to login to Bluesky: %s", exc)
                self.client = None

    def fetch_recent(self) -> List[LeadSignal]:
        if not self.client:
            return []
        queries = self.config.get("search_queries", [])
        limit = self.config.get("limit", 40)
        cutoff = self.cutoff()
        signals: List[LeadSignal] = []
        for query in queries:
            try:
                response = self.client.search_posts(q=query, limit=limit)
            except AtProtocolError as exc:  # noqa: BLE001
                logger.error("Bluesky search failed (%s): %s", query, exc)
                continue
            for post in response.posts:
                created = _parse_datetime(getattr(post.record, "created_at", None))
                if not created or created < cutoff:
                    continue
                author = getattr(post.author, "handle", None)
                signals.append(
                    LeadSignal(
                        platform=self.platform,
                        external_id=post.uri,
                        author=author,
                        content=post.record.text,
                        url=f"https://bsky.app/profile/{author}/post/{post.uri.split('/')[-1]}",
                        posted_at=created,
                        metadata={
                            "query": query,
                            "likes": getattr(post, "like_count", 0),
                            "cid": getattr(post, "cid", None),
                        },
                    )
                )
        return signals

    def reply(self, signal: LeadSignal, message: str) -> bool:
        if not self.client:
            return False
        metadata = signal.metadata or {}
        parent_cid = metadata.get("cid")
        if not parent_cid:
            return False
        try:
            self.client.create_post(
                text=message,
                reply_to={"uri": signal.external_id, "cid": parent_cid},
            )
            return True
        except AtProtocolError as exc:  # noqa: BLE001
            logger.error("Failed to reply on Bluesky: %s", exc)
            return False


def _parse_datetime(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    dt = date_parser.isoparse(value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt

