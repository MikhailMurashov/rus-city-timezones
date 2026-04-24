from pathlib import Path

import pytest

PKL_PATH = Path(__file__).parent.parent / "rus_city_timezones" / "data" / "cities.pkl"


def db_available() -> bool:
    return PKL_PATH.exists() and PKL_PATH.stat().st_size > 0


@pytest.fixture(scope="session")
def require_db():
    if not db_available():
        pytest.skip("cities.pkl not found — run 'python scripts/build_db.py' first")
