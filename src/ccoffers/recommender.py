from __future__ import annotations
from dataclasses import dataclass
from .models import Card, Persona, INTENSITY_MULTIPLIERS, BASE_MONTHLY_SPEND


@dataclass
class ScoredCard:
    card: Card
    annual_net_value: float
    annual_rewards: float
    monthly_rewards: float
    welcome_bonus_prorated: float


def score_card(card: Card, persona: Persona, intensity: dict[str, str]) -> ScoredCard:
    monthly_rewards = 0.0
    weights = persona.weights.model_dump()

    for category in ("travel", "dining", "groceries", "gas", "entertainment", "other"):
        base = BASE_MONTHLY_SPEND[category]
        weight = weights[category]
        multiplier = INTENSITY_MULTIPLIERS.get(intensity.get(category, "moderate"), 1.0)
        rate = getattr(card, f"reward_{category}")
        monthly_rewards += base * weight * multiplier * rate * (card.point_value_cents / 100)

    annual_rewards = monthly_rewards * 12
    # Prorate welcome bonus over 2 years
    welcome_prorated = card.welcome_bonus_value / 2 if card.welcome_bonus_value else 0.0
    annual_net_value = annual_rewards + welcome_prorated - card.annual_fee

    return ScoredCard(
        card=card,
        annual_net_value=annual_net_value,
        annual_rewards=annual_rewards,
        monthly_rewards=monthly_rewards,
        welcome_bonus_prorated=welcome_prorated,
    )


def rank_cards(
    cards: list[Card],
    persona: Persona,
    intensity: dict[str, str],
) -> list[ScoredCard]:
    scored = [score_card(c, persona, intensity) for c in cards]
    return sorted(scored, key=lambda s: s.annual_net_value, reverse=True)
