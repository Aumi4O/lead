{% set brand = prospect.get("primary_brand", "your brand") %}
Hi {{ prospect.get("author") or "there" }}, loved your note about {{ prospect.get("category_hint", "that piece") }}. I curate {{ brand }} drops daily and can share a shortlist that fits your style + timeline. Want me to send over 3 quick picks?
---
{{ prospect.get("author") or "Hey" }}, saw your hunt for {{ prospect.get("category_hint", "something special") }}. I work with a concierge desk that sources {{ brand }} with legit provenance and fast answers. Can I email you a couple of options today?
---
Appreciated the context on {{ prospect.get("platform") }}. If you'd like a discreet line on {{ prospect.get("category_hint", "luxury items") }}, I can pull the freshest {{ brand }} arrivals and loop in a human associate. Interested?


