import json
import re
from pathlib import Path
from thefuzz import fuzz

# Load alias map once at import
_aliases_path = Path(__file__).parent.parent / "data" / "aliases.json"
with open(_aliases_path) as f:
    _alias_map = json.load(f)

# Build reverse lookup: raw variant → clean name
_reverse_map: dict[str, str] = {}
for clean_name, variants in _alias_map.items():
    for v in variants:
        _reverse_map[v.upper()] = clean_name


def clean_merchant(raw: str) -> str:
    """
    Normalize a raw merchant name from a credit card statement.
    1. Strip trailing noise (location codes, numbers, province codes)
    2. Check exact alias map
    3. Fuzzy match against alias variants (threshold 85)
    4. Return best match or cleaned raw name
    """
    # Step 1: basic normalization
    name = raw.upper().strip()
    # Remove trailing codes: " ON", " BC", " QC", " #1234", " 800-"
    name = re.sub(r"\s+#\d+", "", name)
    name = re.sub(r"\s+(ON|BC|AB|QC|MB|SK|NS|NB|NL|PE|NT|NU|YT)$", "", name)
    name = re.sub(r"\s+\d{3,}", "", name)
    name = re.sub(r"\s+800-\S+", "", name)
    name = re.sub(r"\*\S+", "", name).strip()

    # Step 2: exact alias check
    if name in _reverse_map:
        return _reverse_map[name]

    # Step 3: fuzzy match
    best_score = 0
    best_match = None
    for variant, clean in _reverse_map.items():
        score = fuzz.ratio(name, variant)
        if score > best_score:
            best_score = score
            best_match = clean

    if best_score >= 85 and best_match:
        return best_match

    # Step 4: return title-cased cleaned name
    return name.title()