"""FastAPI app: serves the review queue and exposes triage endpoints.

Run:  uvicorn api:app --port 8000   (or `make run`)
Reads LLM connection from the environment (see llm_client.py).
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from llm_client import LLMClient
from triage import triage_ticket

app = FastAPI(title="Inbox Triage Assistant")
_client = LLMClient()
STATIC_DIR = Path(__file__).parent / "static"


def _data_dir() -> Path:
    return Path(os.environ.get("DATA_DIR", str(Path(__file__).parent / "data")))


def _load_tickets():
    return json.loads((_data_dir() / "tickets.json").read_text(encoding="utf-8"))


# In-memory review state (demo only): id -> {"status": ..., "reply": ...}
_reviews: dict[str, dict] = {}


class RawMessage(BaseModel):
    id: str | None = None
    subject: str = ""
    body: str = ""
    channel: str = ""
    from_: str = ""


class ReviewAction(BaseModel):
    id: str
    status: str  # "approved" | "rejected"
    reply: str | None = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/tickets")
def tickets():
    return _load_tickets()


@app.post("/triage")
def triage(msg: RawMessage):
    ticket = {
        "id": msg.id or "ad-hoc",
        "subject": msg.subject,
        "body": msg.body,
        "channel": msg.channel,
        "from": msg.from_,
    }
    return triage_ticket(ticket, _client).model_dump()


@app.get("/triage/all")
def triage_all():
    out = []
    for ticket in _load_tickets():
        res = triage_ticket(ticket, _client).model_dump()
        res["review"] = _reviews.get(ticket["id"], {"status": "pending"})
        out.append({"ticket": ticket, "triage": res})
    return out


@app.post("/review")
def review(action: ReviewAction):
    _reviews[action.id] = {"status": action.status, "reply": action.reply}
    return JSONResponse({"ok": True, "id": action.id, "review": _reviews[action.id]})


@app.get("/")
def index():
    idx = STATIC_DIR / "index.html"
    if idx.is_file():
        return FileResponse(str(idx))
    return JSONResponse({"error": "frontend not found"}, status_code=404)


if STATIC_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
