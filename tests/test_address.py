import pytest
from conftest import db_available

pytestmark = pytest.mark.skipif(
    not db_available(), reason="cities.pkl not found — run 'python scripts/build_db.py' first"
)


def test_g_moskva_format(require_db):
    from rus_city_timezones import get_timezone_from_address
    assert get_timezone_from_address("г. Москва, ул. Тверская, д. 1") == "Europe/Moscow"


def test_novosibirsk_with_index(require_db):
    from rus_city_timezones import get_timezone_from_address
    assert get_timezone_from_address("ул. Ленина 5, Новосибирск, 630001") == "Asia/Novosibirsk"


def test_gorod_prefix(require_db):
    from rus_city_timezones import get_timezone_from_address
    # Казань is UTC+3 (Europe/Moscow timezone zone)
    assert get_timezone_from_address("город Казань, ул. Баумана, д. 10") == "Europe/Moscow"


def test_empty_string_returns_none(require_db):
    from rus_city_timezones import get_timezone_from_address
    assert get_timezone_from_address("") is None


def test_only_noise_returns_none(require_db):
    from rus_city_timezones import get_timezone_from_address
    assert get_timezone_from_address("ул. Ленина, д. 5, кв. 3") is None


def test_vladivostok_address(require_db):
    from rus_city_timezones import get_timezone_from_address
    result = get_timezone_from_address("г. Владивосток, пр. Океанский, д. 25")
    assert result == "Asia/Vladivostok"


def test_yekaterinburg_address(require_db):
    from rus_city_timezones import get_timezone_from_address
    result = get_timezone_from_address("г. Екатеринбург, ул. Малышева, д. 100")
    assert result == "Asia/Yekaterinburg"
