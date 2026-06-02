from __future__ import annotations
from pathlib import Path
from urllib.parse import quote, unquote
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn

from .catalog import load_catalog
from .models import PERSONAS
from .recommender import rank_cards

BASE_DIR = Path(__file__).parent
STATIC_DIR = BASE_DIR.parent.parent / "static"

app = FastAPI(title="Card Match")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
templates.env.filters["urlencode"] = lambda s: quote(str(s), safe="")

_DEFAULT_PERSONA_ID = "traveler"
_DEFAULT_INTENSITY = {c: "moderate" for c in ("travel", "dining", "groceries", "gas", "entertainment", "other")}


def _get_persona(persona_id: str):
    return next((p for p in PERSONAS if p.id == persona_id), PERSONAS[0])


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    cards = load_catalog()
    persona = _get_persona(_DEFAULT_PERSONA_ID)
    ranked = rank_cards(cards, persona, _DEFAULT_INTENSITY)
    return templates.TemplateResponse(request, "index.html", {
        "personas": PERSONAS,
        "active_persona": persona,
        "intensity": _DEFAULT_INTENSITY,
        "ranked": ranked,
        "categories": ["travel", "dining", "groceries", "gas", "entertainment", "other"],
    })


@app.post("/results", response_class=HTMLResponse)
async def results(
    request: Request,
    persona_id: str = Form(_DEFAULT_PERSONA_ID),
    travel: str = Form("moderate"),
    dining: str = Form("moderate"),
    groceries: str = Form("moderate"),
    gas: str = Form("moderate"),
    entertainment: str = Form("moderate"),
    other: str = Form("moderate"),
):
    intensity = {
        "travel": travel,
        "dining": dining,
        "groceries": groceries,
        "gas": gas,
        "entertainment": entertainment,
        "other": other,
    }
    cards = load_catalog()
    persona = _get_persona(persona_id)
    ranked = rank_cards(cards, persona, intensity)
    return templates.TemplateResponse(request, "partials/results.html", {
        "ranked": ranked,
        "active_persona": persona,
    })


@app.get("/card/{card_name:path}", response_class=HTMLResponse)
async def card_detail(request: Request, card_name: str):
    cards = load_catalog()
    card = next((c for c in cards if c.card_name == unquote(card_name)), None)
    if not card:
        return HTMLResponse("<p>Card not found</p>", status_code=404)
    return templates.TemplateResponse(request, "partials/card_detail.html", {
        "card": card,
    })


def serve():
    uvicorn.run("ccoffers.main:app", host="0.0.0.0", port=8000, reload=True)
