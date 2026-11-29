"""Domain logic for age protection, IELTS band calculations, and atomic quota Lua script."""

import calendar
from collections.abc import Sequence
from datetime import date
from decimal import Decimal


def is_under_16_conservative(birth_year: int, birth_month: int, today: date) -> bool:
    """Treat a learner as under 16 through the final calendar day of their 16th birth month."""
    if not (1920 <= birth_year <= 2025):
        raise ValueError("birth_year out of valid range")
    if not (1 <= birth_month <= 12):
        raise ValueError("birth_month must be between 1 and 12")

    sixteenth_year = birth_year + 16
    last_day = calendar.monthrange(sixteenth_year, birth_month)[1]
    cutoff = date(sixteenth_year, birth_month, last_day)
    return today <= cutoff


def _round_ielts_half_step(raw_avg: Decimal) -> Decimal:
    """Round an average score using official IELTS .25 -> .5 and .75 -> +1.0 rules."""
    whole = int(raw_avg)
    frac = raw_avg - Decimal(whole)
    if frac < Decimal("0.25"):
        return Decimal(whole).quantize(Decimal("0.0"))
    if frac < Decimal("0.75"):
        return (Decimal(whole) + Decimal("0.5")).quantize(Decimal("0.0"))
    return Decimal(whole + 1).quantize(Decimal("0.0"))


def ielts_overall(bands: Sequence[float | str | Decimal]) -> Decimal:
    """Calculate overall IELTS band from 4 skill bands."""
    if len(bands) != 4:
        raise ValueError("Exactly 4 skill bands are required")
    avg = sum((Decimal(str(b)) for b in bands), Decimal("0")) / Decimal(4)
    return _round_ielts_half_step(avg)


def ielts_writing_band(
    task1_band: float | str | Decimal, task2_band: float | str | Decimal
) -> Decimal:
    """Calculate IELTS Writing band where Task 2 carries double weight of Task 1."""
    t1 = Decimal(str(task1_band))
    t2 = Decimal(str(task2_band))
    weighted = (t1 + (t2 * Decimal(2))) / Decimal(3)
    return _round_ielts_half_step(weighted)


QUOTA_LUA_SCRIPT: str = """
local consumed = tonumber(ARGV[1])
local p_limit  = tonumber(ARGV[2])
local a_limit  = tonumber(ARGV[3])
local ttl      = tonumber(ARGV[4])

local p_used   = tonumber(redis.call('GET', KEYS[1]) or '0')
local a_used   = tonumber(redis.call('GET', KEYS[2]) or '0')
local topup    = tonumber(redis.call('GET', KEYS[3]) or '0')

local p_rem    = math.max(0, p_limit - p_used)
local a_rem    = math.max(0, a_limit - a_used)
local plan_rem = math.min(p_rem, a_rem)

if plan_rem + topup < consumed then
  return {0, 0, 0}
end

local from_plan  = math.min(consumed, plan_rem)
local from_topup = consumed - from_plan

if from_plan > 0 then
  redis.call('INCRBY', KEYS[1], from_plan)
  redis.call('EXPIRE', KEYS[1], ttl)
  redis.call('INCRBY', KEYS[2], from_plan)
  redis.call('EXPIRE', KEYS[2], ttl)
end

if from_topup > 0 then
  redis.call('DECRBY', KEYS[3], from_topup)
end

return {1, from_plan, from_topup}
"""
