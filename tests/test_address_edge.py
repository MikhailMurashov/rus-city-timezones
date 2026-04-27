import pytest
from conftest import db_available

from rus_city_timezones import get_timezone_from_address
from rus_city_timezones._address import extract_city

pytestmark = pytest.mark.skipif(
    not db_available(),
    reason="cities.pkl not found — run 'python scripts/build_db.py' first",
)


# --- city name only ---


def test_city_name_only(require_db):
    assert get_timezone_from_address("Москва") == "Europe/Moscow"


def test_city_name_only_lowercase(require_db):
    assert get_timezone_from_address("москва") == "Europe/Moscow"


# --- postal code positions ---


def test_index_before_city(require_db):
    assert (
        get_timezone_from_address("630001, Новосибирск, ул. Ленина, д. 1")
        == "Asia/Novosibirsk"
    )


def test_index_after_city(require_db):
    assert (
        get_timezone_from_address("Новосибирск, ул. Ленина, д. 1, 630001")
        == "Asia/Novosibirsk"
    )


# --- г without dot ---


def test_g_without_dot(require_db):
    assert get_timezone_from_address("г Москва, ул. Арбат, д. 5") == "Europe/Moscow"


# --- city after marker ---


def test_city_before_g_marker(require_db):
    assert get_timezone_from_address("Уфа г., ул. Ленина, д. 1") == "Asia/Yekaterinburg"


# --- ambiguous label word — population tiebreak ---


def test_label_word_vs_city_population(require_db):
    # "Новый" is a common Russian word that might appear in DB;
    # "Москва" has far higher population and must win.
    result = get_timezone_from_address("Новый, Москва, ул. Тверская")
    assert result == "Europe/Moscow"


# --- word-level scan inside segment ---


def test_word_scan_in_segment(require_db):
    # "ТЦ Континент Новосибирск" — "Новосибирск" found at word level
    assert (
        get_timezone_from_address("ТЦ Континент Новосибирск, ул. Ленина")
        == "Asia/Novosibirsk"
    )


# --- country name not extracted as city ---


def test_country_name_ignored(require_db):
    assert get_timezone_from_address("Россия, ул. Ленина, д. 1") is None


# --- region segment filtered ---


def test_region_segment_ignored(require_db):
    assert get_timezone_from_address("Московская область, ул. Ленина, д. 1") is None


# --- city in CIS country ---


def test_minsk_address(require_db):
    assert (
        get_timezone_from_address("г. Минск, пр. Независимости, д. 10")
        == "Europe/Minsk"
    )


def test_almaty_address(require_db):
    assert get_timezone_from_address("г. Алматы, ул. Абая, д. 5") == "Asia/Almaty"


# --- extract_city directly ---


def test_extract_city_empty(require_db):
    assert extract_city("") is None


def test_extract_city_only_numbers(require_db):
    assert extract_city("123456") is None


def test_extract_city_only_street(require_db):
    assert extract_city("ул. Ленина, д. 5, кв. 3") is None
