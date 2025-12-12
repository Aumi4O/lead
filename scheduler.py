from __future__ import annotations

import logging
import time
from collections import defaultdict
from pathlib import Path
from typing import Dict, List

import schedule

from lead_agent.connectors import (
    BlueskyConnector,
    MastodonConnector,
    RedditRSSConnector,
    YouTubeConnector,
    collate,
)
from lead_agent.orchestration import maybe_auto_reply
from lead_agent.scorer.scorer import ScoreEngine
from lead_agent.store.db import Store
from lead_agent.store.insights import export_daily_snapshot
from lead_agent.utils.config_loader import load_yaml
from lead_agent.utils.env import Settings, get_settings
from lead_agent.utils.policy import PolicyEnforcer

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("lead-agent")

CONFIG_DIR = Path("lead_agent/config")
PUBLIC_INSIGHTS = Path("public/insights.json")


def load_configs() -> Dict[str, Dict]:
    return {
        "brands": load_yaml(CONFIG_DIR / "brands.yaml"),
        "platforms": load_yaml(CONFIG_DIR / "platforms.yaml"),
        "policy": load_yaml(CONFIG_DIR / "policy.yaml"),
    }


def build_connectors(settings: Settings, platforms: Dict) -> List:
    connectors = []
    if platforms.get("mastodon", {}).get("enabled", False):
        connectors.append(MastodonConnector(settings, platforms["mastodon"]))
    if platforms.get("bluesky", {}).get("enabled", False):
        connectors.append(BlueskyConnector(settings, platforms["bluesky"]))
    if platforms.get("youtube", {}).get("enabled", False):
        connectors.append(YouTubeConnector(settings, platforms["youtube"]))
    if platforms.get("reddit", {}).get("enabled", False):
        connectors.append(RedditRSSConnector(platforms["reddit"]))
    return connectors


def run_once(store: Store, settings: Settings) -> None:
    configs = load_configs()
    policy = PolicyEnforcer(configs["policy"])
    scorer = ScoreEngine(configs["brands"])
    connectors = build_connectors(settings, configs["platforms"])
    connectors_map = {connector.platform: connector for connector in connectors}
    if connectors:
        signals = collate(connectors)
    else:
        logger.warning("No connectors enabled; running export only.")
        signals = []
    logger.info("Fetched %s raw signals", len(signals))
    platform_counts = defaultdict(int)
    for signal in signals:
        if policy.violates_blocked_words(signal.content or ""):
            continue
        score_result = scorer.score(signal)
        prospect = store.upsert_prospect(signal, score_result)
        maybe_auto_reply(
            signal,
            score_result,
            prospect,
            policy=policy,
            connectors_map=connectors_map,
            settings=settings,
            platform_counts=platform_counts,
            store=store,
        )
    export_daily_snapshot(store, PUBLIC_INSIGHTS)
    logger.info("Cycle complete.")


def main() -> None:
    settings = get_settings()
    store = Store(settings.database_url)
    run_once(store, settings)
    schedule.every().day.at("07:00").do(run_once, store=store, settings=settings)
    while True:
        schedule.run_pending()
        time.sleep(30)


if __name__ == "__main__":
    main()

