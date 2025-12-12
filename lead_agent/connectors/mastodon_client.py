from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from mastodon import Mastodon, MastodonError

from lead_agent.connectors.base import Connector, LeadSignal
from lead_agent.utils.env import Settings

logger = logging.getLogger(__name__)


class MastodonConnector(Connector):
    platform = "mastodon"

    def __init__(self, settings: Settings, config: Dict[str, Any]):
        lookback = config.get("lookback_hours", 48)
        super().__init__(config, lookback_hours=lookback)
        self.settings = settings
        if not settings.mastodon_base_url or not settings.mastodon_access_token:
            logger.warning("Mastodon credentials missing; connector disabled.")
            self.client: Optional[Mastodon] = None
        else:
            self.client = Mastodon(
                api_base_url=settings.mastodon_base_url,
                access_token=settings.mastodon_access_token,
            )

    def fetch_recent(self) -> List[LeadSignal]:
        if not self.client:
            return []
        hashtags = self.config.get("hashtags", [])
        limit = self.config.get("limit", 40)
        cutoff = self.cutoff()
        signals: List[LeadSignal] = []
        for tag in hashtags:
            try:
                statuses = self.client.timeline_hashtag(tag, limit=limit)
            except MastodonError as exc:  # noqa: BLE001
                logger.error("Mastodon hashtag fetch failed (%s): %s", tag, exc)
                continue
            for status in statuses:
                if status.created_at < cutoff:
                    continue
                signals.append(
                    LeadSignal(
                        platform=self.platform,
                        external_id=str(status.id),
                        author=status.account.acct if status.account else None,
                        content=status.content,
                        url=status.url,
                        posted_at=status.created_at,
                        metadata={
                            "tag": tag,
                            "reblogs": status.reblogs_count,
                            "favourites": status.favourites_count,
                        },
                    )
                )
        return signals

    def reply(self, signal: LeadSignal, message: str) -> bool:
        if not self.client:
            return False
        try:
            self.client.status_post(
                status=message,
                in_reply_to_id=signal.external_id,
                visibility=self.config.get("visibility", "unlisted"),
            )
            return True
        except MastodonError as exc:  # noqa: BLE001
            logger.error("Failed to reply on Mastodon: %s", exc)
            return False

