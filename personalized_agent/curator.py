from __future__ import annotations

import random
from typing import Dict, List

INVENTORY = [
    {
        "category": "watches",
        "title": "1968 Steel Chronograph",
        "description": "Freshly serviced, box + papers, ready for gifting.",
        "price_hint": "$18k–$22k",
        "media_url": "https://images.unsplash.com/photo-1523275335684-37898b6baf30",
    },
    {
        "category": "handbags",
        "title": "Black Box Kelly 28",
        "description": "Pristine hardware, atelier authenticated, ships worldwide.",
        "price_hint": "$26k",
        "media_url": "https://images.unsplash.com/photo-1503341455253-b2e723bb3dbb",
    },
    {
        "category": "jewelry",
        "title": "Cartier Love Bracelet (YG)",
        "description": "2023 boutique receipt, full kit, concierge delivery available.",
        "price_hint": "$7.9k",
    },
]


def curate_offers(opt_in: Dict) -> List[Dict]:
    categories = opt_in.get("categories") or []
    matches = [item for item in INVENTORY if item["category"] in categories]
    pool = matches or INVENTORY
    picks = random.sample(pool, k=min(3, len(pool)))
    return picks


