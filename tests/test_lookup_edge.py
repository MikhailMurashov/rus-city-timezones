import pytest
from conftest import db_available

from rus_city_timezones import get_timezone
from rus_city_timezones._search import find_city_entry

pytestmark = pytest.mark.skipif(
    not db_available(),
    reason="cities.pkl not found — run 'python scripts/build_db.py' first",
)


# --- whitespace ---


def test_leading_trailing_whitespace(require_db):
    assert get_timezone("  Москва  ") == "Europe/Moscow"


def test_inner_whitespace_not_normalized(require_db):
    # "Москва " with trailing space — still matches after strip in _normalize
    assert get_timezone("Москва ") == "Europe/Moscow"


# --- empty / garbage ---


def test_empty_string_returns_none(require_db):
    assert get_timezone("") is None


def test_numbers_only_returns_none(require_db):
    assert get_timezone("12345") is None


# --- CIS cities ---


def test_minsk(require_db):
    assert get_timezone("Минск") == "Europe/Minsk"


def test_almaty(require_db):
    assert get_timezone("Алматы") == "Asia/Almaty"


def test_kyiv(require_db):
    result = get_timezone("Киев")
    assert result == "Europe/Kyiv"


def test_tashkent(require_db):
    assert get_timezone("Ташкент") == "Asia/Tashkent"


# --- exact_only flag ---


def test_exact_only_hit(require_db):
    entry = find_city_entry("Москва", exact_only=True)
    assert entry is not None
    assert entry["timezone"] == "Europe/Moscow"


def test_exact_only_miss_typo(require_db):
    # Typo should NOT match when exact_only=True
    entry = find_city_entry("Екатеренбург", exact_only=True)
    assert entry is None


# --- cities with hyphen ---


def test_komsomolsk_na_amure(require_db):
    assert get_timezone("Комсомольск-на-Амуре") == "Asia/Vladivostok"


def test_nizhny_novgorod(require_db):
    assert get_timezone("Нижний Новгород") == "Europe/Moscow"
