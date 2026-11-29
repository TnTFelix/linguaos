from datetime import date
from decimal import Decimal

import pytest

from app.domain.pedagogy import (
    QUOTA_LUA_SCRIPT,
    ielts_overall,
    ielts_writing_band,
    is_under_16_conservative,
)


def test_is_under_16_conservative_boundaries() -> None:
    # Born Nov 2010 -> under 16 through Nov 30, 2026; turns 16 on Dec 1, 2026
    assert is_under_16_conservative(2010, 11, date(2026, 11, 1)) is True
    assert is_under_16_conservative(2010, 11, date(2026, 11, 29)) is True
    assert is_under_16_conservative(2010, 11, date(2026, 11, 30)) is True
    assert is_under_16_conservative(2010, 11, date(2026, 12, 1)) is False

    # Leap-year February check: born Feb 2008 -> 2024 is leap year (Feb 29)
    assert is_under_16_conservative(2008, 2, date(2024, 2, 29)) is True
    assert is_under_16_conservative(2008, 2, date(2024, 3, 1)) is False


def test_is_under_16_invalid_inputs() -> None:
    with pytest.raises(ValueError):
        is_under_16_conservative(1800, 5, date(2026, 11, 29))
    with pytest.raises(ValueError):
        is_under_16_conservative(2012, 13, date(2026, 11, 29))


def test_ielts_overall_rounding_vectors() -> None:
    assert ielts_overall([8.5, 8.5, 7.0, 7.5]) == Decimal("8.0")  # 7.875 -> 8.0
    assert ielts_overall([8.0, 8.0, 7.5, 7.5]) == Decimal("8.0")  # 7.75  -> 8.0
    assert ielts_overall([7.5, 7.5, 7.5, 7.0]) == Decimal("7.5")  # 7.375 -> 7.5
    assert ielts_overall([6.5, 6.5, 6.0, 6.0]) == Decimal("6.5")  # 6.25  -> 6.5
    assert ielts_overall([6.5, 6.0, 6.0, 6.0]) == Decimal("6.0")  # 6.125 -> 6.0


def test_ielts_writing_weighted_band() -> None:
    # Task 1 = 6.5, Task 2 = 7.5 -> (6.5 + 15.0)/3 = 7.166... -> 7.0
    assert ielts_writing_band("6.5", "7.5") == Decimal("7.0")
    # Task 1 = 7.0, Task 2 = 8.0 -> (7.0 + 16.0)/3 = 7.666... -> 7.5
    assert ielts_writing_band("7.0", "8.0") == Decimal("7.5")
    # Task 1 = 7.5, Task 2 = 8.0 -> (7.5 + 16.0)/3 = 7.833... -> 8.0
    assert ielts_writing_band("7.5", "8.0") == Decimal("8.0")


def test_quota_lua_script_guards_before_increment() -> None:
    # Ensure GET checks occur strictly before any INCRBY/DECRBY mutation in the Lua script
    check_idx = QUOTA_LUA_SCRIPT.index("if plan_rem + topup < consumed then")
    deny_idx = QUOTA_LUA_SCRIPT.index("return {0, 0, 0}")
    incr_idx = QUOTA_LUA_SCRIPT.index("redis.call('INCRBY'")
    decr_idx = QUOTA_LUA_SCRIPT.index("redis.call('DECRBY'")
    assert check_idx < deny_idx < incr_idx < decr_idx
