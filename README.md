# Lead Agent Starter

Lead Agent Starter is an opinionated, open-source stack for discovering high-intent conversations, scoring the hottest prospects, guiding auto-or human outreach, and handing off curated offers through a companion personalized-agent. It offers:

- **Daily ingestion** from Mastodon, Bluesky (AT Protocol), YouTube, and Reddit RSS.
- **Heuristic + semantic scoring** with configurable brand/policy controls.
- **Composer** that renders Jinja templates and optionally paraphrases via a local Ollama LLM.
- **FastAPI dashboard** to review, action, and mark prospects as contacted.
- **Auto-reply wiring** (optional) with policy guardrails, Ollama paraphrasing, and platform caps.
- **Daily insights export** (no PII) for downstream reporting or SEO add-ons.
- **Personalized offer agent** (`personalized_agent/`) for opt-ins, preference capture, curated offers, and associate handoff.

## Quickstart

```bash
cp .env.example .env  # fill in API keys + landing URL
docker compose up --build
```

The scheduler runs once at startup and then every day at 07:00 UTC (configurable via `cron` in the container). The dashboard lives at `http://localhost:8080`.

## Repository layout

```
lead-agent/
├── scheduler.py              # Daily ingestion + scoring job
├── service.py                # FastAPI dashboard server
├── personalized_agent/       # Opt-in + curated offer microservice
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── lead_agent/
│   ├── config/               # brands.yaml, platforms.yaml, policy.yaml
│   ├── connectors/           # Mastodon, Bluesky, YouTube, Reddit RSS clients
│   ├── composer/             # Templates + compose engine
│   ├── scorer/               # Lexicon + scoring heuristics
│   ├── store/                # SQLite/Postgres persistence helpers
│   ├── utils/                # Env, policy, rate limiting, UTM helpers
│   └── web/                  # FastAPI routes + dashboard template
└── docs/README.md            # Extended documentation & roadmap
```

## Development

1. Install Python 3.11+ and Poetry/pipenv/venv as preferred.
2. `pip install -r requirements.txt`
3. Run unit tests: `pytest`
4. `python scheduler.py` to execute a single ingestion cycle.
5. `uvicorn service:app --reload --port 8080`
6. `uvicorn personalized_agent.app:app --reload --port 8090`

### Personalized agent

- Landing page + form at `http://localhost:8090/`.
- Stores opt-ins in `PERSONALIZED_AGENT_DB` (defaults to `sqlite:///data/personalized_agent.db`).
- Auto-curates 3 sample offers per opt-in (customize `personalized_agent/curator.py`).
- REST endpoints:
  - `POST /opt-in` (JSON payload) -> returns curated offers.
  - `GET /api/opt-ins` -> latest opt-ins for associates.
  - `POST /opt-ins/{id}/handoff` -> mark handed off.

### Auto-reply toggle

Set `AUTO_REPLY_ENABLED=true` in `.env` to let the scheduler auto-compose replies once scores exceed `review_required_score` and policy caps allow. Without credentials the logic is inert but fully wired for Mastodon and Bluesky connectors.

See `docs/README.md` for roadmap items such as auto-reply wiring, SEO add-ons, and intent filtering.


