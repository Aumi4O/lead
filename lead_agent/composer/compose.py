from __future__ import annotations

import random
from functools import lru_cache
from pathlib import Path
from typing import Dict, Optional

import httpx
from jinja2 import Template

from lead_agent.utils.env import Settings, get_settings

TEMPLATE_PATH = Path(__file__).with_suffix(".md")


@lru_cache()
def _templates() -> list[str]:
    if not TEMPLATE_PATH.exists():
        raise FileNotFoundError(f"Missing composer templates at {TEMPLATE_PATH}")
    raw = TEMPLATE_PATH.read_text(encoding="utf-8")
    return [chunk.strip() for chunk in raw.split("---") if chunk.strip()]


def compose_message(
    prospect: Dict[str, str],
    template_idx: Optional[int] = None,
    paraphrase: bool = False,
    settings: Optional[Settings] = None,
) -> str:
    templates = _templates()
    if not templates:
        raise ValueError("No composer templates loaded.")
    if template_idx is None:
        base_template = random.choice(templates)
    else:
        base_template = templates[template_idx % len(templates)]
    jinja_template = Template(base_template)
    rendered = jinja_template.render(prospect=prospect).strip()
    if paraphrase:
        settings = settings or get_settings()
        rendered = _paraphrase_with_ollama(rendered, settings)
    return rendered


def _paraphrase_with_ollama(text: str, settings: Settings) -> str:
    if not settings.ollama_base_url or not settings.ollama_model:
        return text
    payload = {
        "model": settings.ollama_model,
        "prompt": f"Paraphrase the following outreach message. Keep it concise and friendly:\n\n{text}",
        "options": {"temperature": 0.6},
    }
    try:
        with httpx.Client(timeout=15) as client:
            response = client.post(
                f"{settings.ollama_base_url.rstrip('/')}/api/generate",
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            return data.get("response", text).strip()
    except Exception:  # noqa: BLE001
        return text


