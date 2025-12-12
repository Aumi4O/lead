from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

from lead_agent.store.db import Prospect, Store

METHODOLOGY = (
    "Aggregated public posts from Mastodon, Bluesky, YouTube titles/descriptions, and Reddit RSS."
    " No personal identifiers collected or published."
)


def export_daily_snapshot(store: Store, output_path: Path, lookback_hours: int = 72) -> Dict:
    prospects = store.recent_activity(hours=lookback_hours)
    top_brands = Counter()
    top_categories = Counter()
    snippets: List[str] = []
    for prospect in prospects:
        for brand in prospect.matched_brands or []:
            top_brands[brand] += 1
        for category in prospect.matched_categories or []:
            top_categories[category] += 1
    # snippets: top scored content trimmed
    sorted_prospects = sorted(prospects, key=lambda p: p.score, reverse=True)[:3]
    for prospect in sorted_prospects:
        if prospect.content:
            snippets.append(_clean_snippet(prospect.content))
    payload = {
        "snapshot_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "top_brands": [{"brand": brand, "count": count} for brand, count in top_brands.most_common(5)],
        "top_categories": [
            {"category": category, "count": count} for category, count in top_categories.most_common(5)
        ],
        "snippets": snippets,
        "methodology": METHODOLOGY,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def _clean_snippet(content: str, max_length: int = 160) -> str:
    text = " ".join(content.split())
    if len(text) <= max_length:
        return text
    return text[: max_length - 3] + "..."


