from __future__ import annotations

import random
import time
from typing import Dict

from lead_agent.composer.compose import compose_message
from lead_agent.connectors.base import Connector, LeadSignal
from lead_agent.scorer.scorer import ScoreResult
from lead_agent.store.db import Prospect, Store
from lead_agent.utils.env import Settings
from lead_agent.utils.policy import PolicyEnforcer
from lead_agent.utils.utm import append_utm


def maybe_auto_reply(
    signal: LeadSignal,
    score_result: ScoreResult,
    prospect: Prospect,
    *,
    policy: PolicyEnforcer,
    connectors_map: Dict[str, Connector],
    settings: Settings,
    platform_counts: Dict[str, int],
    store: Store,
) -> bool:
    if not settings.auto_reply_enabled:
        return False
    if policy.is_quiet_hours():
        return False
    if policy.requires_review(score_result.score):
        return False
    if prospect.contacted:
        return False
    cap = policy.cap_for_platform(signal.platform)
    sent = platform_counts.get(signal.platform, 0)
    if cap is not None and sent >= cap:
        return False
    connector = connectors_map.get(signal.platform)
    if not connector or not hasattr(connector, "reply"):
        return False
    context = {
        "author": signal.author,
        "primary_brand": (score_result.matched_brands or [None])[0],
        "category_hint": (score_result.matched_categories or [None])[0],
        "platform": signal.platform,
    }
    message = compose_message(
        prospect=context,
        paraphrase=bool(settings.ollama_model),
        settings=settings,
    )
    if settings.landing_url:
        message = f"{message}\n{append_utm(settings.landing_url, f'{signal.platform}:{signal.external_id}')}"
    success = connector.reply(signal, message)
    if success:
        store.mark_contacted(prospect.id)
        platform_counts[signal.platform] = sent + 1
        time.sleep(random.uniform(1.5, 4.0))
    return success


