# Copyright (c) 2012-2024, Abilian SAS

""""""

from __future__ import annotations

import pytz

from abilian.web.forms import filters


def user_tz() -> str:
    # This one is GMT+8 and has no DST (tests should pass any time in year)
    return "Asia/Hong_Kong"


USER_TZ = pytz.timezone(user_tz())


# test filters
def test_strip() -> None:
    strip = filters.strip
    assert strip(None) == ""
    assert strip(4) == 4
    assert strip(" a string ") == "a string"
    assert strip(" voilà ") == "voilà"


def test_uppercase() -> None:
    uppercase = filters.uppercase
    assert uppercase(None) is None
    assert uppercase(4) == 4
    assert uppercase(" a string ") == " A STRING "
    assert uppercase(" Voilà ") == " VOILÀ "


def test_lowercase() -> None:
    lowercase = filters.lowercase
    assert lowercase(None) is None
    assert lowercase(4) == 4
    assert lowercase(" A STRING ") == " a string "
    assert lowercase(" VOILÀ ") == " voilà "
