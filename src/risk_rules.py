from __future__ import annotations

from typing import Dict


def score_transaction(tx: Dict) -> int:
    """Return a simple fraud risk score from 0 to 100."""
    score = 0

    # High-risk devices should increase risk.
    if tx["device_risk_score"] >= 70:
        score += 25
    elif tx["device_risk_score"] >= 40:
        score += 10

    # International transactions should increase risk.
    if tx["is_international"] == 1:
        score += 15

    # High purchase amounts should matter.
    if tx["amount_usd"] >= 1000:
        score += 25
    elif tx["amount_usd"] >= 500:
        score += 10

    # High velocity should increase risk the most.
    if tx["velocity_24h"] >= 6:
        score += 20
    elif tx["velocity_24h"] >= 3:
        score += 5

    # Prior login failures can signal account takeover.
    if tx["failed_logins_24h"] >= 5:
        score += 20
    elif tx["failed_logins_24h"] >= 2:
        score += 10

    # Prior chargeback history should increase risk.
    if tx["prior_chargebacks"] >= 2:
        score += 20
    elif tx["prior_chargebacks"] == 1:
        score += 5

    # Transactions from accounts missing in the account file have no history to
    # vouch for them, so they must not default to the safest score.
    if tx.get("account_found", 1) == 0:
        score += 10

    return max(0, min(score, 100))


def label_risk(score: int) -> str:
    if score >= 50:
        return "high"
    if score >= 30:
        return "medium"
    return "low"
