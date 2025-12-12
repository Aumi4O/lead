from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time
from typing import Dict, Optional

import pytz


@dataclass
class Policy:
    quiet_hours_local: Dict[str, str]
    timezone: str
    max_daily_outbound: int
    review_required_score: float
    cooldown_days_per_user: int
    per_platform_caps: Dict[str, int]
    blocked_words: list[str]


class PolicyEnforcer:
    def __init__(self, policy_config: Dict):
        self.policy = Policy(
            quiet_hours_local=policy_config.get("quiet_hours_local", {"start": "22:00", "end": "07:00"}),
            timezone=policy_config.get("timezone", "UTC"),
            max_daily_outbound=policy_config.get("max_daily_outbound", 50),
            review_required_score=policy_config.get("review_required_score", 70),
            cooldown_days_per_user=policy_config.get("cooldown_days_per_user", 7),
            per_platform_caps=policy_config.get("per_platform_caps", {}),
            blocked_words=policy_config.get("blocked_words", []),
        )
        self.tz = pytz.timezone(self.policy.timezone)

    def is_quiet_hours(self, when: Optional[datetime] = None) -> bool:
        now = when.astimezone(self.tz) if when else datetime.now(self.tz)
        start = _parse_time(self.policy.quiet_hours_local.get("start", "22:00"))
        end = _parse_time(self.policy.quiet_hours_local.get("end", "07:00"))
        if start <= end:
            return start <= now.time() <= end
        # wrap-around (e.g., 22:00-07:00)
        return now.time() >= start or now.time() <= end

    def requires_review(self, score: float) -> bool:
        return score < self.policy.review_required_score

    def violates_blocked_words(self, text: str) -> bool:
        lowered = text.lower()
        return any(word.lower() in lowered for word in self.policy.blocked_words)

    def cap_for_platform(self, platform: str) -> Optional[int]:
        return self.policy.per_platform_caps.get(platform)


def _parse_time(value: str) -> time:
    hour, minute = value.split(":")
    return time(hour=int(hour), minute=int(minute))


