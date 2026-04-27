import re

from rus_city_timezones._search import find_city_entry, find_timezone

# City name component: word starting with uppercase (handles "Нижний Новгород",
# "Комсомольск-на-Амуре", "ЯКУТСК"). Continuation words must also start uppercase
# so trailing street names like "ленина" are not captured.
_CITY_WORD = r"[А-ЯЁ][А-ЯЁа-яё\-]+"
_CITY_NAME = rf"{_CITY_WORD}(?:\s+{_CITY_WORD})*"
_STREET_ABBR = r"(?:улица|ул|проспект|пр-т|пр-кт|пр|переулок|пер|площадь|пл|бульвар|бул|набережная|наб|шоссе|ш|д|кв|стр|к)"

_CITY_PATTERNS = [
    # "г." / "г " before city name
    re.compile(
        rf"(?<![А-ЯЁа-яё])г(?:\.\s*|\s+)({_CITY_NAME})"
        rf"(?=[,\d]|\s+{_STREET_ABBR}\.?(?:\s|,|$)|$)"
    ),
    re.compile(
        rf"город\s+({_CITY_NAME})" rf"(?=[,\d]|\s+{_STREET_ABBR}\.?(?:\s|,|$)|$)"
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
_REGION_SEGMENT = re.compile(
    r"\b(край|область|обл|округ|республик|район|р-н|федерац)\b",
    re.IGNORECASE,
)

# Tokens that look like street/address noise
_STREET_TOKEN = re.compile(
    r"^(улица|ул|проспект|пр-т|пр-кт|пр|переулок|пер|площадь|пл|бульвар|бул|набережная|наб|шоссе|ш|д|кв|стр|к|обл|респ|р-н|АО|г)\.$|^\d+$",
    re.IGNORECASE,
)

_STREET_PREFIX = re.compile(
    r"^\s*(улица|ул|проспект|пр-т|пр-кт|пр|переулок|пер|площадь|пл|бульвар|бул|набережная|наб|шоссе|ш)\s*\.?\s+",
    re.IGNORECASE,
)

# Standalone words that are country names, not cities
_NOT_A_CITY = re.compile(
    r"^(россия|казахстан|украина|беларусь|белоруссия|грузия|армения|азербайджан|узбекистан|таджикистан|киргизия|туркменистан|молдова|молдавия)$",
    re.IGNORECASE,
)


def _clean(text: str) -> str:
    cleaned = _NOISE.sub("", text)
    cleaned = re.sub(r"^[^А-ЯЁа-яёA-Za-z]+|[^А-ЯЁа-яёA-Za-z]+$", "", cleaned)
    return cleaned.strip()


def _candidate_entry(word: str) -> dict | None:
    """Return DB entry if word resolves to a city, else None."""
    if _NOT_A_CITY.match(word):
        return None
    return find_city_entry(word, exact_only=True)


def extract_city(address: str) -> str | None:
    # Step 1 — regex match on explicit city markers (fuzzy allowed downstream)
    for pat in _CITY_PATTERNS:
        m = pat.search(address)
        if m:
            candidate = _clean(m.group(1)).strip(" -")
            if candidate:
                return candidate

    # Step 2 — fallback: collect all exact-matching candidates across segments,
    # then pick the one with highest population to avoid matching label words
    # (e.g. "НОВЫЙ" before "Москва" in "НОВЫЙ, замена. Москва, ул...").
    segments = [s.strip() for s in address.split(",")]
    best_name: str | None = None
    best_pop: int = -1

    for seg in segments:
        if _STREET_PREFIX.match(seg):
            continue
        if _REGION_SEGMENT.search(seg):
            continue
        cleaned = _clean(seg).strip(" -")
        if len(cleaned) < 4:
            continue
        if _STREET_TOKEN.match(cleaned):
            continue
        if not re.search(r"[А-ЯЁа-яё]{4,}", cleaned):
            continue

        # Try whole cleaned segment
        entry = _candidate_entry(cleaned)
        if entry:
            pop = entry.get("population", 0)
            if pop > best_pop:
                best_pop = pop
                best_name = cleaned
            continue  # segment matched; no need for word-level scan

        # Try individual words — catches "ТЦ Континент Новосибирск" → "Новосибирск"
        for word in cleaned.split():
            if len(word) >= 4 and re.search(r"[А-ЯЁа-яё]{4,}", word):
                entry = _candidate_entry(word)
                if entry:
                    pop = entry.get("population", 0)
                    if pop > best_pop:
                        best_pop = pop
                        best_name = word

    return best_name


def get_timezone_from_address(address: str) -> str | None:
    city = extract_city(address)
    return find_timezone(city) if city else None
