from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, List, Tuple

from rapidfuzz import fuzz

from lead_agent.connectors.base import LeadSignal
from lead_agent.scorer import lexicon


@dataclass
class ScoreResult:
    score: float
    reasons: List[str]
    matched_brands: List[str]
    matched_categories: List[str]


class ScoreEngine:
    def __init__(self, brands_config: Dict):
        self.brand_keywords = lexicon.load_brand_keywords(brands_config)
        self.brand_categories = {
            entry["name"]: entry.get("categories", []) for entry in brands_config.get("brands", [])
        }

    def score(self, signal: LeadSignal) -> ScoreResult:
        reasons: List[str] = []
        score = 0.0
        text = (signal.content or "").lower()
        matched_brands, brand_score = self._score_brands(text)
        if matched_brands:
            score += brand_score
            reasons.append(f"Brand match: {', '.join(matched_brands)}")
        intent_score = sum(8 for phrase in lexicon.PURCHASE_INTENT_PHRASES if phrase in text)
        if intent_score:
            score += intent_score
            reasons.append("Purchase intent language detected")
        recency_score = self._recency_bonus(signal)
        score += recency_score
        reasons.append(f"Recency bonus +{recency_score:.1f}")
        engagement_score = self._engagement(signal)
        if engagement_score:
            score += engagement_score
            reasons.append(f"Engagement signal +{engagement_score:.1f}")
        matched_categories = self._categories_for_brands(matched_brands)
        return ScoreResult(
            score=round(score, 2),
            reasons=reasons,
            matched_brands=matched_brands,
            matched_categories=matched_categories,
        )

    def _score_brands(self, text: str) -> Tuple[List[str], float]:
        matches: List[str] = []
        total = 0.0
        for brand, keywords in self.brand_keywords.items():
            for keyword in keywords:
                confidence = fuzz.partial_ratio(keyword, text)
                if confidence >= 80:
                    matches.append(brand)
                    total += 12
                    break
        return matches, total

    def _recency_bonus(self, signal: LeadSignal) -> float:
        now = datetime.now(timezone.utc)
        age_hours = max(0.1, (now - signal.posted_at).total_seconds() / 3600)
        # 0-30 points linearly decaying across RECENCY_DECAY_HOURS
        decay_window = lexicon.RECENCY_DECAY_HOURS
        bonus = max(0.0, 30 - (age_hours / decay_window) * 30)
        return bonus

    def _engagement(self, signal: LeadSignal) -> float:
        metadata = signal.metadata or {}
        likes = metadata.get("likes") or metadata.get("favourites") or 0
        comments = metadata.get("comments") or metadata.get("replies_count") or 0
        reblogs = metadata.get("reblogs") or 0
        return min(15.0, 0.5 * likes + 1.0 * comments + 0.3 * reblogs)

    def _categories_for_brands(self, brands: List[str]) -> List[str]:
        categories: List[str] = []
        for brand in brands:
            categories.extend(self.brand_categories.get(brand, []))
        return sorted(set(categories))


