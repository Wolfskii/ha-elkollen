"""Municipality -> price area lookup (Sweden's 290 municipalities).

Data: municipality/area mapping from boio.se's open API (grid-area boundaries follow
municipalities; 17 municipalities straddle two price areas).
"""

from __future__ import annotations

import json
from pathlib import Path
import unicodedata

DATA = Path(__file__).parent / "municipalities.json"


def norm(text: str) -> str:
    """Case- and accent-insensitive form: 'Göteborg' -> 'goteborg'."""
    s = unicodedata.normalize("NFKD", text.casefold())
    return "".join(ch for ch in s if not unicodedata.combining(ch)).strip()


def load_places(path: Path = DATA) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def search_places(places: list[dict], query: str, limit: int = 15) -> list[dict]:
    """Exact name first, then names starting with the query, then names containing it."""
    q = norm(query)
    if not q:
        return []
    exact, starts, contains = [], [], []
    for p in places:
        n = norm(p["n"])
        if n == q:
            exact.append(p)
        elif n.startswith(q):
            starts.append(p)
        elif q in n:
            contains.append(p)
    return (exact if exact else starts + contains)[:limit]
