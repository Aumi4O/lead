from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx
from dateutil import parser as date_parser

from lead_agent.connectors.base import Connector, LeadSignal
from lead_agent.utils.env import Settings

logger = logging.getLogger(__name__)
YOUTUBE_SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"


class YouTubeConnector(Connector):
    platform = "youtube"

    def __init__(self, settings: Settings, config: Dict[str, Any]):
        lookback = config.get("lookback_hours", 48)
        super().__init__(config, lookback_hours=lookback)
        self.api_key = settings.youtube_api_key
        if not self.api_key:
            logger.warning("YouTube API key missing; connector disabled.")

    def fetch_recent(self) -> List[LeadSignal]:
        if not self.api_key:
            return []
        params = {
            "part": "snippet",
            "type": "video",
            "maxResults": self.config.get("limit", 25),
            "order": "date",
            "key": self.api_key,
        }
        cutoff = self.cutoff()
        params["publishedAfter"] = cutoff.isoformat().replace("+00:00", "Z")
        signals: List[LeadSignal] = []
        queries = self.config.get("search_queries", [])
        channels = self.config.get("channel_ids", [])
        with httpx.Client(timeout=10) as client:
            for query in queries:
                response = client.get(YOUTUBE_SEARCH_URL, params={**params, "q": query})
                if response.status_code != 200:
                    logger.error("YouTube search failed (%s): %s", query, response.text)
                    continue
                for item in response.json().get("items", []):
                    snippet = item.get("snippet", {})
                    published = _parse(snippet.get("publishedAt"))
                    if not published or published < cutoff:
                        continue
                    video_id = item["id"]["videoId"]
                    signals.append(
                        LeadSignal(
                            platform=self.platform,
                            external_id=video_id,
                            author=snippet.get("channelTitle"),
                            content=f"{snippet.get('title')} — {snippet.get('description')}",
                            url=f"https://www.youtube.com/watch?v={video_id}",
                            posted_at=published,
                            metadata={"query": query},
                        )
                    )
            for channel in channels:
                response = client.get(
                    YOUTUBE_SEARCH_URL,
                    params={**params, "channelId": channel, "q": ""},
                )
                if response.status_code != 200:
                    logger.error("YouTube channel fetch failed (%s): %s", channel, response.text)
                    continue
                for item in response.json().get("items", []):
                    snippet = item.get("snippet", {})
                    published = _parse(snippet.get("publishedAt"))
                    if not published or published < cutoff:
                        continue
                    video_id = item["id"]["videoId"]
                    signals.append(
                        LeadSignal(
                            platform=self.platform,
                            external_id=video_id,
                            author=snippet.get("channelTitle"),
                            content=f"{snippet.get('title')} — {snippet.get('description')}",
                            url=f"https://www.youtube.com/watch?v={video_id}",
                            posted_at=published,
                            metadata={"channel_id": channel},
                        )
                    )
        return signals


def _parse(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    dt = date_parser.isoparse(value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


