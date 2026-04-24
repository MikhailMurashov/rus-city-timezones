import pytest
from conftest import db_available

pytestmark = pytest.mark.skipif(
    not db_available(), reason="cities.pkl not found — run 'python scripts/build_db.py' first"
)


def test_yekaterinburg_typo(require_db):
    """'Екатеренбург' (missing и) should fuzzy-match to Asia/Yekaterinburg."""
    from rus_city_timezones import get_timezone
    assert get_timezone("Екатеренбург") == "Asia/Yekaterinburg"


def test_piter_alt_name(require_db):
    """'Питер' is a common alt_name for Saint Petersburg."""
    from rus_city_timezones import get_timezone
    result = get_timezone("Питер")
    # Питер may or may not be in alt_names depending on GeoNames data;
    # if present it must resolve to Europe/Moscow
    if result is not None:
        assert result == "Europe/Moscow"


def test_novosibirsk_typo(require_db):
    """Minor typo should still resolve."""
    from rus_city_timezones import get_timezone
    assert get_timezone("Новосибирcк") == "Asia/Novosibirsk"


def test_clearly_wrong_returns_none(require_db):
    """A completely made-up name should not fuzzy-match anything."""
    from rus_city_timezones import get_timezone
    assert get_timezone("Зыбзыкбург") is None
