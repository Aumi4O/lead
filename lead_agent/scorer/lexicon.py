PURCHASE_INTENT_PHRASES = [
    "ready to buy",
    "looking for recommendations",
    "need advice on",
    "where can i buy",
    "what's the best",
    "dm me offers",
    "budget",
    "price point",
]

RECENCY_DECAY_HOURS = 72


def load_brand_keywords(brands_config):
    mapping = {}
    for entry in brands_config.get("brands", []):
        name = entry["name"]
        keywords = entry.get("keywords", [])
        mapping[name] = [kw.lower() for kw in keywords] + [name.lower()]
    return mapping


