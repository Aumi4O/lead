from __future__ import annotations

from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from lead_agent.store.db import Store
from lead_agent.utils.env import get_settings

app = FastAPI(title="Lead Agent Dashboard")
templates = Jinja2Templates(directory="lead_agent/web/templates")
store = Store()
settings = get_settings()

public_dir = Path("public")
public_dir.mkdir(exist_ok=True)
app.mount("/public", StaticFiles(directory=public_dir), name="public")


@app.get("/", response_class=HTMLResponse)
def dashboard(
    request: Request,
    min_score: float = 0,
    include_contacted: bool = False,
    limit: int = 50,
):
    prospects = store.fetch_top_prospects(
        limit=min(limit, 200),
        min_score=min_score,
        include_contacted=include_contacted,
    )
    stats = store.stats()
    context = {
        "request": request,
        "prospects": prospects,
        "stats": stats,
        "landing_url": settings.landing_url,
        "min_score": min_score,
        "include_contacted": include_contacted,
    }
    return templates.TemplateResponse("dashboard.html", context)


@app.post("/prospects/{prospect_id}/contacted")
def mark_contacted(prospect_id: int):
    store.mark_contacted(prospect_id)
    return {"status": "ok"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/insights.json")
def insights():
    path = public_dir / "insights.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="insights not generated yet")
    import json

    return JSONResponse(content=json.loads(path.read_text(encoding="utf-8")))

