from datetime import UTC, date, datetime, time, timedelta

from .calendar_kr import SEOUL, InvalidBirth, resolve_local, solar_date
from .luck import annual, cycles
from .pillars import analyze, cycle, day_index, hour_pair, month_index
from .terms import interval, year_month


def calculate(birth, as_of, rules_version):
    return calculate_with_day(birth, as_of, rules_version)[0]


def calculate_with_day(birth, as_of, rules_version):
    if rules_version != "v1" or birth["timeZone"] != "Asia/Seoul":
        raise InvalidBirth("UNSUPPORTED_RULES")
    if as_of.tzinfo is None or not 1900 <= as_of.year <= 2029:
        raise InvalidBirth("AS_OF_OUT_OF_RANGE")
    as_of = as_of.astimezone(UTC)
    today = as_of.astimezone(SEOUL).date()
    if not 1901 <= today.year <= 2029:
        raise InvalidBirth("AS_OF_OUT_OF_RANGE")
    day = solar_date(birth["calendar"], **birth["date"], leap=birth["leapMonth"])
    if not date(1901, 1, 1) <= day <= today:
        raise InvalidBirth("DATE_OUT_OF_RANGE")

    warnings = []
    start = end = hour = None
    d = day_index(day)
    if birth["birthTime"] is None:
        warnings.append("UNKNOWN_TIME")
    else:
        local = datetime.combine(day, time.fromisoformat(birth["birthTime"]))
        start = resolve_local(local)
        if start > as_of:
            raise InvalidBirth("FUTURE_BIRTH")
        end = min(start + timedelta(minutes=1), as_of + timedelta(microseconds=1))
        hour = hour_pair(d, local.hour)

    left, right = interval(day, start, end, as_of)
    year, offset = year_month(left)
    month = month_index(year, offset) if left == right else None
    if month is None:
        warnings.append("TERM_AMBIGUOUS")
    pillars = {
        "year": cycle(year - 4) if year == year_month(right)[0] else None,
        "month": cycle(month) if month is not None else None,
        "day": cycle(d),
        "hour": hour,
    }
    elements, relations = analyze(pillars, d)
    current = annual(d, as_of)
    if current is None:
        warnings.append("ANNUAL_AMBIGUOUS")
    return dict(rulesVersion=rules_version, asOf=as_of, pillars=pillars,
                elements=elements, tenGods=relations,
                luckCycles=cycles(year, month, left, start, end,
                                  birth["directionBasis"], warnings),
                annualLuck=current, warnings=warnings), day
