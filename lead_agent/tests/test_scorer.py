from datetime import datetime, timedelta, timezone

from lead_agent.connectors.base import LeadSignal
from lead_agent.scorer.scorer import ScoreEngine

BRANDS = {
    "brands": [
        {"name": "Rolex", "categories": ["watches"], "keywords": ["rolex", "daytona"]},
    ]
}


def test_scoring_boosts_brand_and_intent():
    engine = ScoreEngine(BRANDS)
    signal = LeadSignal(
        platform="mastodon",
        external_id="1",
        author="buyer",
        content="Need advice on a Rolex Daytona purchase. Budget 20k.",
        url=None,
        posted_at=datetime.now(timezone.utc) - timedelta(hours=1),
        metadata={"likes": 3},
    )
    result = engine.score(signal)
    assert result.score > 40
    assert "Brand match" in " ".join(result.reasons)
    assert "Rolex" in result.matched_brands


