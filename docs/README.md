# Lead Agent Documentation

## Daily job (scheduler)

1. Load platform + policy configs (`lead_agent/config/*.yaml`).
2. Instantiate connectors for every enabled platform.
3. Fetch posts from the last 24–72 hours (platform specific windows).
4. Normalize into `LeadSignal` dataclasses.
5. Score each signal using `lead_agent.scorer.scorer.ScoreEngine`.
6. Persist via `lead_agent.store.db.Store` (dedupe on platform + external ID).
7. Respect policy guardrails (quiet hours, per-platform caps, cooldowns).
8. Auto-compose + send replies for approved prospects when `AUTO_REPLY_ENABLED=true`.
9. Export `public/insights.json` (aggregated, anonymous metrics).
10. Touch `public/sitemap.xml` and update `public/ai-summary.json` timestamps (optional SEO add-on).

## Dashboard

- FastAPI + Jinja template renders the day’s hottest prospects.
- Actions: mark contacted, snooze, open source link, copy composed reply.
- Filter by platform, brand, score, and contact status.
- Aggregated metrics (total prospects, contacted count, caps usage).

## Config files

| File | Purpose |
|------|---------|
| `config/brands.yaml` | Canonical brand/category dictionary + keyword lists |
| `config/platforms.yaml` | Per-platform feed/search selections, windows, and limits |
| `config/policy.yaml` | Quiet hours, caps, cooldowns, blocked words |

All configs are YAML and hot-reload friendly. The scheduler watches modification times to re-load without restart.

## Personalized offer agent

- Lives under `personalized_agent/`.
- FastAPI landing page + form (`/`) that surfaces latest `public/insights.json`.
- `POST /opt-in` captures preferences and immediately curates 3 sample offers.
- `GET /api/opt-ins` + `POST /opt-ins/{id}/handoff` support human associate workflows.
- Stores data in `PERSONALIZED_AGENT_DB` (SQLite by default).

## Roadmap

- LLM intent filter (Ollama or hosted) before executing replies.
- Template multi-arm bandit to pick best-performing outreach copy.
- Semantic brand matcher (FAISS/Chroma) for misspellings and lookalikes.
- Redirector microservice for richer UTM analytics.
- Human-in-the-loop batching (review queue with scheduled slots).
- Engagement feedback loop (reward scoring model with post-reply metrics).
- Source expansion: additional Mastodon instances, Bluesky queries, Reddit feeds.
- Production hardening: Postgres, auth on dashboard, OTel tracing.


