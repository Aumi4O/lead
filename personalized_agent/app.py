from __future__ import annotations

import json
from pathlib import Path
from typing import List

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from personalized_agent import curator
from personalized_agent.schemas import Offer, OptInRequest, OptInResponse
from personalized_agent.store import PersonalizedStore

public_dir = Path("public")
insights_path = public_dir / "insights.json"

app = FastAPI(title="Personalized Offer Agent")
templates = Jinja2Templates(directory="personalized_agent/templates")
store = PersonalizedStore()


@app.get("/", response_class=HTMLResponse)
async def landing(request: Request):
    insights = _load_insights()
    recent = store.list_opt_ins(limit=5)
    return templates.TemplateResponse(
        "optin.html",
        {
            "request": request,
            "insights": insights,
            "recent": recent,
        },
    )


@app.post("/opt-in", response_model=OptInResponse)
async def opt_in(payload: OptInRequest):
    record = store.create_opt_in(payload.model_dump())
    offers = curator.curate_offers(payload.model_dump())
    store.update_offers(record.id, offers)
    return OptInResponse(
        id=record.id,
        created_at=record.created_at,
        status="curated",
        offers=[Offer(**offer) for offer in offers],
    )


@app.get("/api/opt-ins", response_model=List[OptInResponse])
async def list_opt_ins(limit: int = 20):
    records = store.list_opt_ins(limit=limit)
    responses = []
    for record in records:
        offers = [Offer(**offer) for offer in record.curated_offers or []]
        responses.append(
            OptInResponse(
                id=record.id,
                created_at=record.created_at,
                status=record.status,
                offers=offers,
            )
        )
    return responses


@app.post("/opt-ins/{opt_in_id}/handoff")
async def handoff(opt_in_id: int):
    store.mark_handoff(opt_in_id)
    return {"status": "handoff_scheduled"}


def _load_insights():
    if not insights_path.exists():
        return {}
    try:
        return json.loads(insights_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


