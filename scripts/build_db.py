"""
Build script: downloads GeoNames data and creates cities.pkl.

Usage:
    python scripts/build_db.py
    python scripts/build_db.py --cities-file cities1000.zip
    python scripts/build_db.py --countries RU,BY,KZ
    python scripts/build_db.py --cities-file allCountries.zip --countries RU

Downloads ~206MB of data. Run this before releasing the package.
"""

import argparse
import json
import os
import pickle
import ssl
import unicodedata
import urllib.request
import zipfile
from pathlib import Path

CIS_COUNTRIES = {"RU", "UA", "BY", "KZ", "UZ", "TJ", "KG", "TM", "AZ", "AM", "GE", "MD"}

# Manual timezone overrides applied after DB build.
# Key: country code. Value: replacement IANA timezone for ALL cities of that country.
# Reason: GeoNames data may lag behind real-world timezone changes.
# KZ: Kazakhstan abolished regional zones in 2024, unified to Asia/Almaty (UTC+5).
COUNTRY_TIMEZONE_OVERRIDES: dict[str, str] = {
    "KZ": "Asia/Almaty",
}

GEONAMES_BASE_URL = "https://download.geonames.org/export/dump/"
ALT_NAMES_URL = "https://download.geonames.org/export/dump/alternateNamesV2.zip"

SCRIPTS_DIR = Path(__file__).parent
OUTPUT_PATH = (
    Path(__file__).parent.parent / "rus_city_timezones" / "data" / "cities.pkl"
)


def _normalize(s: str) -> str:
    return unicodedata.normalize("NFC", s).casefold()


def _make_ssl_context() -> ssl.SSLContext:
    """Return an SSL context with certifi CA bundle if available, else system default."""
    try:
        import certifi

        ctx = ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        ctx = ssl.create_default_context()
    return ctx


def _download(url: str, dest_dir: str) -> str:
    filename = url.split("/")[-1]
    dest = os.path.join(dest_dir, filename)
    if os.path.exists(dest):
        size_mb = os.path.getsize(dest) // (1024 * 1024)
        print(f"  Already exists: {dest} ({size_mb} MB), skipping download.")
        return dest
    print(f"Downloading {url} ...")
    ctx = _make_ssl_context()
    with urllib.request.urlopen(url, context=ctx) as resp, open(dest, "wb") as fout:
        chunk_size = 1024 * 1024  # 1 MB
        downloaded = 0
        while True:
            chunk = resp.read(chunk_size)
            if not chunk:
                break
            fout.write(chunk)
            downloaded += len(chunk)
            print(
                f"\r  {downloaded // (1024 * 1024)} MB downloaded...",
                end="",
                flush=True,
            )
    print(f"\r  Saved to {dest} ({downloaded // (1024 * 1024)} MB)")
    return dest


def _unzip_single(zip_path: str, member_name: str, dest_dir: str) -> str:
    dest = os.path.join(dest_dir, member_name)
    print(f"Extracting {member_name} ...")
    with zipfile.ZipFile(zip_path) as zf:
        zf.extract(member_name, dest_dir)
    return dest


def load_cities(txt_path: str, countries: set[str]) -> dict[str, dict]:
    """
    Parse cities*.txt and return dict keyed by geonameid (str).
    Columns (tab-separated):
      0: geonameid, 1: name, 8: country_code, 14: population, 17: timezone
    """
    cities: dict[str, dict] = {}
    with open(txt_path, encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 18:
                continue
            country = parts[8]
            if country not in countries:
                continue
            geonameid = parts[0]
            name = parts[1]
            try:
                population = int(parts[14])
            except ValueError:
                population = 0
            timezone = parts[17]
            cities[geonameid] = {
                "name": name,
                "timezone": timezone,
                "population": population,
                "country": country,
            }
    txt_name = Path(txt_path).name
    print(
        f"  Loaded {len(cities)} cities from {txt_name} (countries: {sorted(countries)})"
    )
    return cities


def load_ru_alt_names(txt_path: str, geoname_ids: set[str]) -> dict[str, list[str]]:
    """
    Parse alternateNamesV2.txt and return dict: geonameid -> list of Russian alt names.
    Columns (tab-separated):
      0: alternateNameId, 1: geonameid, 2: isolanguage, 3: alternate name
    """
    alt_names: dict[str, list[str]] = {}
    print("Parsing alternateNamesV2.txt (this may take a moment) ...")
    with open(txt_path, encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 4:
                continue
            if parts[2] != "ru":
                continue
            # Skip names that expired before 2010
            to_year = parts[9].strip() if len(parts) > 9 else ""
            if to_year:
                try:
                    if int(to_year[:4]) < 2010:
                        continue
                except ValueError:
                    pass
            gid = parts[1]
            if gid not in geoname_ids:
                continue
            alt_name = parts[3].strip()
            if alt_name:
                alt_names.setdefault(gid, []).append(alt_name)
    print(f"  Found ru alt_names for {len(alt_names)} cities")
    return alt_names


def build_db(
    cities: dict[str, dict], alt_names: dict[str, list[str]]
) -> dict[str, dict]:
    """
    Build the lookup dict. Keys are normalized names (NFC casefold).
    On conflict, keep entry with higher population.
    """
    db: dict[str, dict] = {}

    def _add(name: str, city: dict) -> None:
        norm = _normalize(name)
        existing = db.get(norm)
        if existing is None or city["population"] > existing["population"]:
            db[norm] = city

    for gid, city_entry in cities.items():
        _add(city_entry["name"], city_entry)
        for alt_name in alt_names.get(gid, []):
            _add(alt_name, city_entry)

    # Apply manual overrides: region takes precedence over country.
    for norm_key in db:
        entry = db[norm_key]
        country = entry["country"]
        if country in COUNTRY_TIMEZONE_OVERRIDES:
            db[norm_key] = {**entry, "timezone": COUNTRY_TIMEZONE_OVERRIDES[country]}

    return db


def main(cities_file: str, countries: list[str] | None = None) -> None:
    countries = countries or CIS_COUNTRIES
    cities_zip_name = cities_file
    cities_url = GEONAMES_BASE_URL + cities_zip_name
    cities_txt_name = cities_zip_name.replace(".zip", ".txt")

    download_dir = str(SCRIPTS_DIR)
    cities_zip = _download(cities_url, download_dir)
    cities_txt = _unzip_single(cities_zip, cities_txt_name, download_dir)

    alt_zip = _download(ALT_NAMES_URL, download_dir)
    alt_txt = _unzip_single(alt_zip, "alternateNamesV2.txt", download_dir)

    cities = load_cities(cities_txt, countries)
    alt_names = load_ru_alt_names(alt_txt, set(cities.keys()))

    db = build_db(cities, alt_names)
    print(f"  DB has {len(db)} entries (names + alt_names)")

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "wb") as f:
        pickle.dump(db, f, protocol=pickle.HIGHEST_PROTOCOL)
    size_kb = OUTPUT_PATH.stat().st_size // 1024
    print(f"Saved cities.pkl ({size_kb} KB) -> {OUTPUT_PATH}")

    json_path = OUTPUT_PATH.with_suffix(".json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)
    json_kb = json_path.stat().st_size // 1024
    print(f"Saved cities.json ({json_kb} KB) -> {json_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build cities.pkl from GeoNames data.")
    parser.add_argument(
        "--cities-file",
        default="cities5000.zip",
        help="GeoNames cities archive name (default: cities5000.zip).",
    )
    parser.add_argument(
        "--countries",
        default=None,
        help="Comma-separated ISO country codes (default: CIS_COUNTRIES). "
        "Example: --countries RU,BY,KZ",
    )
    args = parser.parse_args()

    main(args.cities_file, args.countries)
