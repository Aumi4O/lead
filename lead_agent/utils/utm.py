from hashlib import sha256
from urllib.parse import urlencode, urlparse, urlunparse, parse_qs


def hash_id(value: str) -> str:
    digest = sha256(value.encode("utf-8")).hexdigest()
    return digest[:12]


def append_utm(url: str, content_id: str) -> str:
    if not url:
        return url
    parsed = urlparse(url)
    query = parse_qs(parsed.query)
    query.update(
        {
            "utm_source": ["lead-agent"],
            "utm_medium": ["reply"],
            "utm_campaign": ["concierge"],
            "utm_content": [hash_id(content_id)],
        }
    )
    encoded = urlencode(query, doseq=True)
    return urlunparse(parsed._replace(query=encoded))


