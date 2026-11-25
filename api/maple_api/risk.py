"""Deterministic credit risk score (0-100, higher = riskier). Fictional rules for the lab."""
from __future__ import annotations

TIER_POINTS = {"A": 0, "B": 10, "C": 25, "D": 40}


def risk_score(amount: float, annual_revenue: float, term_months: int,
               credit_tier: str, years_in_business: int) -> int:
    score = 20
    ratio = amount / annual_revenue if annual_revenue > 0 else 99
    if ratio > 1:
        score += 40
    elif ratio > 0.5:
        score += 25
    elif ratio > 0.25:
        score += 10
    score += TIER_POINTS.get(credit_tier.upper(), 40)
    if years_in_business < 2:
        score += 15
    if term_months > 84:
        score += 5
    return max(0, min(100, score))
