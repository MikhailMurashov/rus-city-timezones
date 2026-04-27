import re

from rus_city_timezones._search import find_timezone

_CITY_PATTERNS = [
    # "г." / "г " before city name — lookbehind prevents matching "г" inside words.
    # Lookahead stops at comma, digit, end-of-string, or street abbreviation/full form.
    re.compile(
        r"(?<![А-ЯЁа-яё])г(?:\.\s*|\s+)([А-ЯЁа-яё][А-ЯЁа-яё\s\-]+?)(?=[,\d]|\s+(?:улица|ул|проспект|пр-т|пр-кт|пр|переулок|пер|площадь|пл|бульвар|бул|набережная|наб|шоссе|ш|д|кв|стр|к)\.?(?:\s|,|$)|$)"
    ),
    re.compile(
        r"город\s+([А-ЯЁа-яё][А-ЯЁа-яё\s\-]+?)(?=[,\d]|\s+(?:улица|ул|проспект|пр-т|пр-кт|пр|переулок|пер|площадь|пл|бульвар|бул|набережная|наб|шоссе|ш|д|кв|стр|к)\.?(?:\s|,|$)|$)"
    ),
    # City name BEFORE marker: "Уфа г." / "Нижний Новгород г"
    re.compile(
        r"([А-ЯЁа-яё][А-ЯЁа-яё\-]+(?:\s+[А-ЯЁа-яё][А-ЯЁа-яё\-]+)?)\s+г\.?(?=\s*[,\s]|\s*$)"
    ),
]

# Tokens that are definitely not city names
_NOISE = re.compile(
    r"\b(улица|ул\.?|проспект|пр-т|пр-кт|пр\.?|переулок|пер\.?|площадь|пл\.?|бульвар|бул\.?|набережная|наб\.?|шоссе|ш\.?|д\.?|кв\.?|стр\.?|к\.?|область|обл\.?|край|район|р-н|респ\.?|АО|автономный|\d{6}|\d+)\b",
    re.IGNORECASE,
)

# Segments that describe an administrative region, not a city.
# Skipped in fallback to avoid fuzzy-matching oblast adjectives to city names.
_REGION_SEGMENT = re.compile(
    r"\b(край|область|обл|округ|республик|район|р-н|федерац)\b",
    re.IGNORECASE,
)

# Tokens that look like street/address noise (abbreviations with dots or pure digits)
_STREET_TOKEN = re.compile(
    r"^(улица|ул|проспект|пр-т|пр-кт|пр|переулок|пер|площадь|пл|бульвар|бул|набережная|наб|шоссе|ш|д|кв|стр|к|обл|респ|р-н|АО|г)\.$|^\d+$",
    re.IGNORECASE,
)

# Split by comma only (not whitespace) to keep multi-word city names intact.
_STREET_PREFIX = re.compile(
    r"^\s*(улица|ул|проспект|пр-т|пр-кт|пр|переулок|пер|площадь|пл|бульвар|бул|набережная|наб|шоссе|ш)\s*\.?\s+",
    re.IGNORECASE,
)


def _clean(text: str) -> str:
    """Remove noise words and stray punctuation from a text fragment."""
    cleaned = _NOISE.sub("", text)
    # Strip leading/trailing non-Cyrillic/non-alpha characters (dots, spaces, dashes)
    cleaned = re.sub(r"^[^А-ЯЁа-яёA-Za-z]+|[^А-ЯЁа-яёA-Za-z]+$", "", cleaned)
    return cleaned.strip()


def extract_city(address: str) -> str | None:
    # Step 1 — regex match on explicit city markers
    for pat in _CITY_PATTERNS:
        m = pat.search(address)
        if m:
            candidate = _clean(m.group(1)).strip(" -")
            if candidate:
                return candidate

    # Step 2 — fallback: try each comma-separated segment after noise removal.
    segments = [s.strip() for s in address.split(",")]
    for seg in segments:
        # Skip segments that start with a street-type marker (ул., пр., etc.)
        if _STREET_PREFIX.match(seg):
            continue
        # Skip administrative region descriptors — they fuzzy-match wrong cities.
        if _REGION_SEGMENT.search(seg):
            continue
        # Remove noise abbreviations and numbers from the segment
        cleaned = _clean(seg).strip(" -")
        # Skip empty, very short, or pure-number fragments
        if len(cleaned) < 4:
            continue
        # Skip if the cleaned token looks like street noise
        if _STREET_TOKEN.match(cleaned):
            continue
        # Only try segments that are plausible Cyrillic city names
        if not re.search(r"[А-ЯЁа-яё]{4,}", cleaned):
            continue
        tz = find_timezone(cleaned, exact_only=True)
        if tz:
            return cleaned
    return None


def get_timezone_from_address(address: str) -> str | None:
    city = extract_city(address)
    return find_timezone(city) if city else None
