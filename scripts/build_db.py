"""
Build script: downloads GeoNames data and creates cities.pkl.

Usage:
    python scripts/build_db.py

Downloads ~206MB of data. Run this before releasing the package.
"""

import os
import pickle
import ssl
import tempfile
import unicodedata
import urllib.request
import zipfile
from pathlib import Path

CIS_COUNTRIES = {"RU", "UA", "BY", "KZ", "UZ", "TJ", "KG", "TM", "AZ", "AM", "GE", "MD"}

CITIES_URL = "https://download.geonames.org/export/dump/cities5000.zip"
ALT_NAMES_URL = "https://download.geonames.org/export/dump/alternateNamesV2.zip"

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


def load_cities(txt_path: str) -> dict[str, dict]:
    """
    Parse cities5000.txt and return dict keyed by geonameid (str).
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
            if country not in CIS_COUNTRIES:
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
    print(f"  Loaded {len(cities)} CIS cities from cities5000.txt")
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

    def _add(key: str, entry: dict) -> None:
        key = _normalize(key)
        existing = db.get(key)
        if existing is None or entry["population"] > existing["population"]:
            db[key] = entry

    for gid, entry in cities.items():
        _add(entry["name"], entry)
        for alt in alt_names.get(gid, []):
            _add(alt, entry)

    return db


def main() -> None:
    tmpdir = tempfile.mkdtemp(prefix="geonames_")
    try:
        cities_zip = _download(CITIES_URL, tmpdir)
        cities_txt = _unzip_single(cities_zip, "cities5000.txt", tmpdir)

        alt_zip = _download(ALT_NAMES_URL, tmpdir)
        alt_txt = _unzip_single(alt_zip, "alternateNamesV2.txt", tmpdir)

        cities = load_cities(cities_txt)
        alt_names = load_ru_alt_names(alt_txt, set(cities.keys()))

        db = build_db(cities, alt_names)
        print(f"  DB has {len(db)} entries (names + alt_names)")

        OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(OUTPUT_PATH, "wb") as f:
            pickle.dump(db, f, protocol=pickle.HIGHEST_PROTOCOL)
        size_kb = OUTPUT_PATH.stat().st_size // 1024
        print(f"Saved cities.pkl ({size_kb} KB) -> {OUTPUT_PATH}")
    finally:
        import shutil

        shutil.rmtree(tmpdir, ignore_errors=True)
        print("Cleaned up temp directory.")


if __name__ == "__main__":
    main()
