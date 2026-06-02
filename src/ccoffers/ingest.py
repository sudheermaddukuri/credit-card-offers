from __future__ import annotations
import csv
import json
import sys
from pathlib import Path

from .models import Card, Deal
from .catalog import _CATALOG_PATH, _build_catalog

# ── Field sets ────────────────────────────────────────────────────────────────

CARD_REQUIRED = {
    "card_name", "issuer", "annual_fee", "apr_low", "apr_high", "credit_tier",
    "reward_travel", "reward_dining", "reward_groceries", "reward_other",
}
DEAL_REQUIRED = {
    "deal_id", "card_name", "issuer", "deal_type", "title", "description",
}

_CARD_FLOATS = {
    "annual_fee", "apr_low", "apr_high",
    "reward_travel", "reward_dining", "reward_groceries",
    "reward_gas", "reward_entertainment", "reward_other",
    "point_value_cents", "welcome_bonus_value", "welcome_bonus_spend",
}
_CARD_INTS = {"welcome_bonus_days"}
_DEAL_FLOATS = {"value_usd"}

# ── Detect CSV type ────────────────────────────────────────────────────────────

def _detect(headers: list[str]) -> str:
    if "reward_travel" in headers:
        return "cards"
    if "deal_type" in headers:
        return "deals"
    return "unknown"

# ── Coerce rows ────────────────────────────────────────────────────────────────

def _coerce_card(row: dict) -> dict:
    out: dict = {}
    for k, v in row.items():
        v = (v or "").strip()
        if k in _CARD_FLOATS:
            out[k] = float(v) if v else 0.0
        elif k in _CARD_INTS:
            out[k] = int(v) if v else 90
        elif k in ("perks", "tags"):
            out[k] = [p.strip() for p in v.split("|") if p.strip()] if v else []
        else:
            out[k] = v
    out.setdefault("card_image", "")
    out.setdefault("deals", [])
    return out


def _coerce_deal(row: dict) -> dict:
    out: dict = {}
    for k, v in row.items():
        v = (v or "").strip()
        if k in _DEAL_FLOATS:
            out[k] = float(v) if v else 0.0
        elif k == "is_active":
            out[k] = v.lower() in ("true", "1", "yes") if v else True
        elif k in ("expires_at", "merchant"):
            out[k] = v if v else None
        else:
            out[k] = v
    return out

# ── Validate ───────────────────────────────────────────────────────────────────

def _validate_card(row: dict, rownum: int) -> list[str]:
    errors: list[str] = []
    missing = CARD_REQUIRED - set(k for k, v in row.items() if v != "")
    if missing:
        errors.append(f"row {rownum}: missing required fields: {', '.join(sorted(missing))}")
        return errors
    if row.get("credit_tier") not in ("fair", "good", "excellent"):
        errors.append(
            f"row {rownum}: credit_tier must be fair/good/excellent, got '{row.get('credit_tier')}'"
        )
    try:
        Card.model_validate({**row, "deals": []})
    except Exception as exc:
        # Strip Pydantic URL lines from output
        msg = "\n".join(
            l for l in str(exc).splitlines() if not l.strip().startswith("For further")
        )
        errors.append(f"row {rownum}: {msg}")
    return errors


def _validate_deal(row: dict, rownum: int) -> list[str]:
    errors: list[str] = []
    missing = DEAL_REQUIRED - set(k for k, v in row.items() if v != "")
    if missing:
        errors.append(f"row {rownum}: missing required fields: {', '.join(sorted(missing))}")
        return errors
    if row.get("deal_type") not in ("sign_up_bonus", "limited_offer", "merchant_offer"):
        errors.append(
            f"row {rownum}: deal_type must be sign_up_bonus/limited_offer/merchant_offer, got '{row.get('deal_type')}'"
        )
    try:
        Deal.model_validate(row)
    except Exception as exc:
        msg = "\n".join(
            l for l in str(exc).splitlines() if not l.strip().startswith("For further")
        )
        errors.append(f"row {rownum}: {msg}")
    return errors

# ── Catalog helpers ────────────────────────────────────────────────────────────

def _load_raw() -> list[dict]:
    if not _CATALOG_PATH.exists():
        _build_catalog()
    return json.loads(_CATALOG_PATH.read_text())


def _save_raw(data: list[dict]) -> None:
    _CATALOG_PATH.write_text(json.dumps(data, indent=2))


def _changed_keys(existing: dict, incoming: dict, skip: set[str]) -> list[str]:
    return [k for k, v in incoming.items() if k not in skip and existing.get(k) != v]

# ── Ingest cards ───────────────────────────────────────────────────────────────

def ingest_cards(rows: list[dict]) -> dict:
    result = {"added": 0, "updated": 0, "skipped": 0, "errors": [], "updates": []}

    valid: list[dict] = []
    for i, row in enumerate(rows, 1):
        errs = _validate_card(row, i)
        if errs:
            result["errors"].extend(errs)
            result["skipped"] += 1
        else:
            valid.append(row)

    if not valid:
        return result

    catalog = _load_raw()
    by_name: dict[str, dict] = {c["card_name"]: c for c in catalog}

    for row in valid:
        name = row["card_name"]
        if name in by_name:
            changed = _changed_keys(by_name[name], row, skip={"deals", "card_image"})
            if changed:
                by_name[name].update({k: v for k, v in row.items() if k != "deals"})
                result["updates"].append(f"  ↻  '{name}' — updated: {', '.join(changed)}")
                result["updated"] += 1
            else:
                result["updates"].append(f"  —  '{name}' — no changes, skipped")
                result["skipped"] += 1
        else:
            by_name[name] = row
            result["updates"].append(f"  +  '{name}' — added")
            result["added"] += 1

    _save_raw(list(by_name.values()))
    return result

# ── Ingest deals ───────────────────────────────────────────────────────────────

def ingest_deals(rows: list[dict]) -> dict:
    result = {"added": 0, "updated": 0, "skipped": 0, "errors": [], "updates": []}

    valid: list[dict] = []
    for i, row in enumerate(rows, 1):
        errs = _validate_deal(row, i)
        if errs:
            result["errors"].extend(errs)
            result["skipped"] += 1
        else:
            valid.append(row)

    if not valid:
        return result

    catalog = _load_raw()
    by_name: dict[str, dict] = {c["card_name"]: c for c in catalog}

    for row in valid:
        card_name = row["card_name"]
        if card_name not in by_name:
            result["errors"].append(
                f"  ✗  deal '{row['deal_id']}': card '{card_name}' not in catalog — ingest the card first"
            )
            result["skipped"] += 1
            continue

        card = by_name[card_name]
        card.setdefault("deals", [])
        deals_by_id: dict[str, dict] = {d["deal_id"]: d for d in card["deals"]}
        deal_id = row["deal_id"]

        if deal_id in deals_by_id:
            changed = _changed_keys(deals_by_id[deal_id], row, skip=set())
            if changed:
                deals_by_id[deal_id].update(row)
                card["deals"] = list(deals_by_id.values())
                result["updates"].append(f"  ↻  deal '{deal_id}' on '{card_name}' — updated: {', '.join(changed)}")
                result["updated"] += 1
            else:
                result["updates"].append(f"  —  deal '{deal_id}' — no changes, skipped")
                result["skipped"] += 1
        else:
            card["deals"].append(row)
            result["updates"].append(f"  +  deal '{deal_id}' on '{card_name}' — added")
            result["added"] += 1

    _save_raw(list(by_name.values()))
    return result

# ── CLI entrypoint ─────────────────────────────────────────────────────────────

def main() -> None:
    if len(sys.argv) < 2:
        print("Usage:  uv run ingest <path-to-csv>")
        print("        uv run ingest data/imports/sample_cards.csv")
        print("        uv run ingest data/imports/sample_deals.csv")
        sys.exit(1)

    csv_path = Path(sys.argv[1])
    if not csv_path.exists():
        print(f"✗  File not found: {csv_path}")
        sys.exit(1)

    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        headers = list(reader.fieldnames or [])
        rows = list(reader)

    mode = _detect(headers)
    if mode == "unknown":
        print("✗  Cannot detect CSV type.")
        print("   For cards: include a 'reward_travel' column.")
        print("   For deals: include a 'deal_type' column.")
        sys.exit(1)

    noun = "card" if mode == "cards" else "deal"
    print(f"\n  File   : {csv_path.name}")
    print(f"  Type   : {mode}")
    print(f"  Rows   : {len(rows)}")
    print()

    coerced = [_coerce_card(r) for r in rows] if mode == "cards" else [_coerce_deal(r) for r in rows]
    result = ingest_cards(coerced) if mode == "cards" else ingest_deals(coerced)

    # Validation errors
    if result["errors"]:
        print("  Errors:")
        for e in result["errors"]:
            print(f"    ✗  {e}")
        print()

    # Row-level changes
    for line in result["updates"]:
        print(line)

    # Summary
    print()
    total_ok = result["added"] + result["updated"]
    print(f"  ✓  {result['added']} new {noun}{'s' if result['added'] != 1 else ''} added")
    if result["updated"]:
        print(f"  ↻  {result['updated']} {noun}{'s' if result['updated'] != 1 else ''} updated")
    if result["skipped"]:
        print(f"  —  {result['skipped']} row{'s' if result['skipped'] != 1 else ''} skipped")
    print(f"  Catalog → {_CATALOG_PATH}")
    print()

    sys.exit(0 if not result["errors"] else 1)
