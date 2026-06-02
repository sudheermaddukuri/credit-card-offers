from __future__ import annotations
from pydantic import BaseModel, Field
from typing import Literal


class Deal(BaseModel):
    deal_id: str
    card_name: str
    issuer: str
    deal_type: Literal["sign_up_bonus", "limited_offer", "merchant_offer"]
    title: str
    description: str
    value_usd: float
    expires_at: str | None = None   # ISO date string or None
    merchant: str | None = None
    is_active: bool = True


class Card(BaseModel):
    card_name: str
    issuer: str
    card_image: str = ""            # path under /static/img/ or empty
    annual_fee: float
    apr_low: float
    apr_high: float
    credit_tier: Literal["good", "excellent", "fair"]
    reward_travel: float = 1.0      # multiplier, e.g. 3.0 = 3x
    reward_dining: float = 1.0
    reward_groceries: float = 1.0
    reward_gas: float = 1.0
    reward_entertainment: float = 1.0
    reward_other: float = 1.0
    point_value_cents: float = 1.0  # 1.0 = flat cashback, 2.0 = transferable points
    welcome_bonus_value: float = 0.0
    welcome_bonus_spend: float = 0.0
    welcome_bonus_days: int = 90
    perks: list[str] = Field(default_factory=list)
    apply_url: str = ""
    tags: list[str] = Field(default_factory=list)
    deals: list[Deal] = Field(default_factory=list)


class SpendingWeights(BaseModel):
    travel: float
    dining: float
    groceries: float
    gas: float
    entertainment: float
    other: float


class Persona(BaseModel):
    id: str
    label: str
    icon: str
    tagline: str
    weights: SpendingWeights


INTENSITY_MULTIPLIERS = {"light": 0.5, "moderate": 1.0, "heavy": 1.8}

BASE_MONTHLY_SPEND = {
    "travel": 500.0,
    "dining": 400.0,
    "groceries": 500.0,
    "gas": 200.0,
    "entertainment": 150.0,
    "other": 800.0,
}

PERSONAS: list[Persona] = [
    Persona(
        id="traveler",
        label="Traveler",
        icon="✈️",
        tagline="Flights, hotels & miles are your currency",
        weights=SpendingWeights(travel=0.40, dining=0.20, groceries=0.08, gas=0.05, entertainment=0.07, other=0.20),
    ),
    Persona(
        id="foodie",
        label="Foodie",
        icon="🍽️",
        tagline="Restaurants, delivery, and great wine",
        weights=SpendingWeights(travel=0.10, dining=0.40, groceries=0.15, gas=0.05, entertainment=0.10, other=0.20),
    ),
    Persona(
        id="homebody",
        label="Homebody",
        icon="🏠",
        tagline="Groceries, streaming, and home essentials",
        weights=SpendingWeights(travel=0.05, dining=0.10, groceries=0.40, gas=0.10, entertainment=0.15, other=0.20),
    ),
    Persona(
        id="family",
        label="Family",
        icon="👨‍👩‍👧",
        tagline="Gas, groceries, and everything in between",
        weights=SpendingWeights(travel=0.08, dining=0.15, groceries=0.30, gas=0.20, entertainment=0.07, other=0.20),
    ),
]
