import json
import re
from pathlib import Path
from cardsense.cleaner import clean_merchant
from cardsense.claude_client import ask_claude


# Load card registry
_cards_path = Path(__file__).parent.parent / "data" / "cards.json"
with open(_cards_path) as f:
    CARD_REGISTRY = json.load(f)


CATEGORY_MAP = {
    "Groceries": [
        "costco", "walmart", "loblaws", "metro", "real canadian superstore",
        "no frills", "food basics", "sobeys", "freshco", "iga", "provigo",
        "safeway", "save on foods", "farm boy", "t&t"
    ],
    "Dining": [
        "mcdonald", "tim hortons", "starbucks", "uber eats", "skip the dishes",
        "doordash", "restaurant", "pizza", "sushi", "thai", "indian", "chinese",
        "burger", "cafe", "coffee", "bar ", "pub ", "grill", "bistro", "kitchen"
    ],
    "Gas": [
        "petro-canada", "shell", "esso", "costco gas", "canadian tire gas",
        "ultramar", "pioneer", "chevron", "husky", "sunoco"
    ],
    "Travel": [
        "air canada", "westjet", "airbnb", "hotel", "marriott", "hilton",
        "hyatt", "expedia", "booking.com", "via rail", "porter", "swoop",
        "aeroplan", "hertz", "enterprise", "avis", "budget rent"
    ],
    "Subscriptions": [
        "netflix", "spotify", "apple", "google", "amazon prime", "disney",
        "crave", "paramount", "microsoft", "adobe", "dropbox", "youtube"
    ],
    "Shopping": [
        "amazon", "walmart", "best buy", "the bay", "hudson", "indigo",
        "chapters", "sport chek", "canadian tire", "winners", "homesense",
        "ikea", "uniqlo", "h&m", "gap", "zara"
    ],
    "Health": [
        "shoppers drug", "rexall", "pharma", "dental", "medical", "clinic",
        "hospital", "physio", "optom", "goodlife", "equinox", "gym"
    ],
    "Utilities": [
        "hydro", "rogers", "bell canada", "telus", "enbridge", "union gas",
        "cogeco", "videotron", "shaw", "eastlink"
    ],
}


def categorize(merchant_clean: str) -> str:
    name_lower = merchant_clean.lower()
    for category, keywords in CATEGORY_MAP.items():
        for kw in keywords:
            if kw in name_lower:
                return category
    return "Other"


def detect_card_from_text(text: str) -> str | None:
    """Try to detect which card a statement belongs to using keywords."""
    text_upper = text.upper()
    for card_id, card in CARD_REGISTRY.items():
        for kw in card.get("keywords", []):
            if kw in text_upper:
                return card_id
    return None


def detect_card_with_claude(text: str) -> str | None:
    """Fallback: ask Claude to identify the card issuer."""
    snippet = text[:800]  # just the header
    prompt = f"""The following text is from a Canadian credit card statement header.
Identify the card issuer name and card product name.
Respond ONLY with a JSON object: {{"issuer": "...", "card_name": "..."}}

Statement text:
{snippet}"""
    try:
        response = ask_claude(prompt)
        # Strip any markdown fences
        clean = response.strip().strip("```json").strip("```").strip()
        return clean  # caller parses it
    except Exception:
        return None


def parse_transactions_with_claude(md_text: str, card_id: str) -> list[dict]:
    """
    Send the markdown statement to Claude and get back structured transactions.
    """
    card = CARD_REGISTRY.get(card_id, {})
    card_name = card.get("name", "Unknown Card")

    system = """You are a financial data parser. Extract transactions from 
credit card statement text. Return ONLY valid JSON — no markdown, no explanation.
Skip: payments to the card, credits marked as payments, balance transfers.
Include: all purchases and fees."""

    prompt = f"""Parse all transactions from this {card_name} credit card statement.

Return a JSON array of objects. Each object must have exactly these fields:
- date: "YYYY-MM-DD"
- merchant_raw: exact merchant name as it appears in the statement
- amount: number (positive = charge, negative = credit/refund)

Statement text:
{md_text}

Return ONLY the JSON array. No explanation. No markdown fences."""

    response = ask_claude(prompt, system=system, max_tokens=4096)

    # Strip markdown fences if present
    clean = response.strip()
    if clean.startswith("```"):
        clean = re.sub(r"^```[a-z]*\n?", "", clean)
        clean = re.sub(r"\n?```$", "", clean)

    try:
        raw_transactions = json.loads(clean)
    except json.JSONDecodeError:
        print(f"    Warning: Could not parse Claude's response for {card_name}")
        return []

    # Enrich each transaction
    transactions = []
    for t in raw_transactions:
        merchant_clean = clean_merchant(t.get("merchant_raw", ""))
        category = categorize(merchant_clean)
        transactions.append({
            "date": t.get("date", ""),
            "merchant_raw": t.get("merchant_raw", ""),
            "merchant_clean": merchant_clean,
            "category": category,
            "amount": float(t.get("amount", 0)),
            "card_id": card_id,
        })

    return transactions