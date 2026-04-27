import unicodedata

from rapidfuzz import process

from rus_city_timezones._db import _load


def _normalize(s: str) -> str:
    return unicodedata.normalize("NFC", s).casefold().strip()


def find_timezone(city: str, exact_only: bool = False) -> str | None:
    db = _load()
    key = _normalize(city)
    entry = db.get(key)
    if entry:
        return entry["timezone"]

    if exact_only:
        return None

    result = process.extractOne(key, db.keys(), score_cutoff=85)
    if result:
        return db[result[0]]["timezone"]

    return None
