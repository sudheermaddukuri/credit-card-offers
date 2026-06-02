from __future__ import annotations
import json
from pathlib import Path
from .models import Card, Deal

_CATALOG_PATH = Path(__file__).parent.parent.parent / "data" / "catalog.json"
_SEED_CARDS = Path(__file__).parent.parent.parent / "data" / "seed" / "cards.json"
_SEED_DEALS = Path(__file__).parent.parent.parent / "data" / "seed" / "deals.json"


def _build_catalog() -> None:
    cards_raw = json.loads(_SEED_CARDS.read_text())
    deals_raw = json.loads(_SEED_DEALS.read_text())

    # Group deals by card_name
    deals_by_card: dict[str, list[dict]] = {}
    for d in deals_raw:
        deals_by_card.setdefault(d["card_name"], []).append(d)

    for card in cards_raw:
        card["deals"] = deals_by_card.get(card["card_name"], [])

    _CATALOG_PATH.write_text(json.dumps(cards_raw, indent=2))


def load_catalog() -> list[Card]:
    if not _CATALOG_PATH.exists():
        _build_catalog()
    raw = json.loads(_CATALOG_PATH.read_text())
    return [Card.model_validate(c) for c in raw]
