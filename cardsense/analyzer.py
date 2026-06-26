import json
from pathlib import Path
from cardsense.claude_client import ask_claude


_cards_path = Path(__file__).parent.parent / "data" / "cards.json"
with open(_cards_path) as f:
    CARD_REGISTRY = json.load(f)


# Which card earns most per category — update as your wallet changes
OPTIMAL_CARD_BY_CATEGORY = {
    "Dining":        "amex-cobalt",      # 5x MR
    "Groceries":     "amex-cobalt",      # 5x MR
    "Gas":           "cibc-costco-mc",   # 3% cash back
    "Travel":        "td-infinite-visa", # 3x TDR
    "Subscriptions": "amex-cobalt",      # 2x MR
    "Shopping":      "td-infinite-visa", # 2x TDR
    "Health":        "td-infinite-visa",
    "Utilities":     "td-infinite-visa",
    "Other":         "td-infinite-visa",
}

# Approximate point/cash back value per dollar spent, per card
EARN_RATE = {
    "amex-cobalt":      {"Dining": 0.05, "Groceries": 0.05, "default": 0.01},
    "cibc-costco-mc":   {"Gas": 0.03, "Dining": 0.03, "default": 0.01},
    "td-infinite-visa": {"Travel": 0.03, "default": 0.02},
    "wealthsimple-cash": {"default": 0.01},
}


def get_earn_rate(card_id: str, category: str) -> float:
    rates = EARN_RATE.get(card_id, {})
    return rates.get(category, rates.get("default", 0.01))


def flag_misroutes(transactions: list[dict]) -> list[dict]:
    """Add optimal_card and is_misrouted to each transaction."""
    for t in transactions:
        cat = t.get("category", "Other")
        optimal = OPTIMAL_CARD_BY_CATEGORY.get(cat, "td-infinite-visa")
        t["optimal_card"] = optimal
        t["is_misrouted"] = (t["card_id"] != optimal and t["amount"] > 0)

        # Calculate missed rewards
        if t["is_misrouted"]:
            actual_rate = get_earn_rate(t["card_id"], cat)
            optimal_rate = get_earn_rate(optimal, cat)
            t["missed_rewards"] = round(
                t["amount"] * (optimal_rate - actual_rate), 2
            )
        else:
            t["missed_rewards"] = 0.0

    return transactions


def compute_summary(transactions: list[dict], card_ids: list[str]) -> dict:
    """Compute per-card totals, category totals, merchant totals."""
    summary = {
        "total": 0.0,
        "by_card": {},
        "by_category": {},
        "by_merchant": {},
        "misroutes": [],
        "annual_opportunity_cost": 0.0,
    }

    for card_id in card_ids:
        summary["by_card"][card_id] = 0.0

    for t in transactions:
        if t["amount"] <= 0:
            continue  # skip credits
        cid = t["card_id"]
        cat = t["category"]
        merch = t["merchant_clean"]
        amt = t["amount"]

        summary["total"] += amt
        summary["by_card"][cid] = summary["by_card"].get(cid, 0.0) + amt
        summary["by_category"][cat] = summary["by_category"].get(cat, 0.0) + amt
        summary["by_merchant"][merch] = summary["by_merchant"].get(merch, 0.0) + amt

        if t.get("is_misrouted"):
            summary["misroutes"].append(t)
            summary["annual_opportunity_cost"] += t.get("missed_rewards", 0) * 12

    summary["annual_opportunity_cost"] = round(
        summary["annual_opportunity_cost"], 2
    )
    return summary