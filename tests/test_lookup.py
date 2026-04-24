import pytest
from conftest import db_available

pytestmark = pytest.mark.skipif(
    not db_available(), reason="cities.pkl not found — run 'python scripts/build_db.py' first"
)


def test_moscow(require_db):
    from rus_city_timezones import get_timezone
    assert get_timezone("Москва") == "Europe/Moscow"


def test_novosibirsk(require_db):
    from rus_city_timezones import get_timezone
    assert get_timezone("Новосибирск") == "Asia/Novosibirsk"


def test_nonexistent_returns_none(require_db):
    from rus_city_timezones import get_timezone
    assert get_timezone("Несуществующий") is None


def test_case_insensitive_lower(require_db):
    from rus_city_timezones import get_timezone
    assert get_timezone("москва") == "Europe/Moscow"


def test_case_insensitive_upper(require_db):
    from rus_city_timezones import get_timezone
    assert get_timezone("МОСКВА") == "Europe/Moscow"


def test_saint_petersburg(require_db):
    from rus_city_timezones import get_timezone
    assert get_timezone("Санкт-Петербург") == "Europe/Moscow"


def test_vladivostok(require_db):
    from rus_city_timezones import get_timezone
    assert get_timezone("Владивосток") == "Asia/Vladivostok"


def test_yekaterinburg_exact(require_db):
    from rus_city_timezones import get_timezone
    assert get_timezone("Екатеринбург") == "Asia/Yekaterinburg"
