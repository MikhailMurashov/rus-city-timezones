import unicodedata

from rapidfuzz import process

from rus_city_timezones._db import _load


def _normalize(s: str) -> str:
    return unicodedata.normalize("NFC", s).casefold().strip()


def find_city_entry(city: str, exact_only: bool = False) -> dict | None:
    """Return the full DB entry for a city, or None if not found."""
    db = _load()
    key = _normalize(city)
    entry = db.get(key)
    if entry:
        return entry
    if exact_only:
        return None
    result = process.extractOne(key, db.keys(), score_cutoff=85)
    if result:
        return db[result[0]]
    return None


def find_timezone(
    city: str, exact_only: bool = False, min_population: int = 0
) -> str | None:
    entry = find_city_entry(city, exact_only=exact_only)
    if entry and entry.get("population", 0) >= min_population:
        return entry["timezone"]
    return None
