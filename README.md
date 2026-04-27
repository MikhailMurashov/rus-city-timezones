# rus-city-timezones

Python library that returns the IANA timezone for a Russian or CIS city name.
Lookup is fully local and fast (first call <10ms, subsequent calls <1ms).

## Installation

```bash
pip install rus-city-timezones
```

## Usage

```python
from rus_city_timezones import get_timezone, get_timezone_from_address

# Exact lookup
get_timezone("Новосибирск")          # "Asia/Novosibirsk"
get_timezone("Москва")               # "Europe/Moscow"
get_timezone("Питер")                # "Europe/Moscow"  (via alt_name)
get_timezone("Екатеренбург")         # "Asia/Yekaterinburg"  (fuzzy match)
get_timezone("Несуществующий")       # None

# Extract timezone from a free-form Russian address
get_timezone_from_address("г. Москва, ул. Тверская, д. 1")
# "Europe/Moscow"

get_timezone_from_address("ул. Ленина 5, Новосибирск, 630001")
# "Asia/Novosibirsk"
```

## Accuracy

Validated on 64 924 real Russian delivery addresses:

| Metric | Value |
|--------|-------|
| Exact match | 65.4% |
| Correct UTC offset (same zone or equivalent offset) | 80.8% |
| Coverage (address resolved to any timezone) | 87.8% |
| Not found | 12.2% |
| Mismatch | 7.0% |

Throughput: ~19 500 addresses/s, median latency 0.01 ms.

## How it works

- `get_timezone(city)` — normalises the input (Unicode NFC + casefold), then
  tries an exact dict lookup. If that fails, it falls back to
  [rapidfuzz](https://github.com/maxbachmann/RapidFuzz) fuzzy matching with a
  score cutoff of 85.
- `get_timezone_from_address(address)` — extracts the city name from a
  free-form Russian address string using regex patterns (`г.`, `город`, `г `),
  then falls back to scanning comma-separated segments and individual words
  (picking the candidate with the highest population). Calls `get_timezone`
  on the extracted name.

## Building the database

The package ships with a pre-built `cities.pkl`. To regenerate it (e.g. after
updating GeoNames data):

```bash
python scripts/build_db.py
```

This downloads two GeoNames dump files (~206 MB total):

- `cities5000.zip` — all settlements with population >= 5000
- `alternateNamesV2.zip` — alternate names per language (used for Russian alt_names)

Temporary files are deleted automatically. The resulting `cities.pkl` (~300 KB)
is saved to `rus_city_timezones/data/`.

## Data attribution

Data from [GeoNames](https://www.geonames.org) (CC BY 4.0).
See <https://creativecommons.org/licenses/by/4.0/> for the licence terms.

## Covered countries

Russia (RU), Ukraine (UA), Belarus (BY), Kazakhstan (KZ), Uzbekistan (UZ),
Tajikistan (TJ), Kyrgyzstan (KG), Turkmenistan (TM), Azerbaijan (AZ),
Armenia (AM), Georgia (GE), Moldova (MD).

## License

MIT — see [LICENSE](LICENSE).
