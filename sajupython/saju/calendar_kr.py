from datetime import UTC, date, datetime
from importlib.resources import files
from zoneinfo import ZoneInfo

from korean_lunar_calendar import KoreanLunarCalendar

with files("tzdata.zoneinfo.Asia").joinpath("Seoul").open("rb") as source:
    SEOUL = ZoneInfo.from_file(source, key="Asia/Seoul")


class InvalidBirth(ValueError):
    pass


def solar_date(calendar, year, month, day, leap):
    converter = KoreanLunarCalendar()
    if calendar == "SOLAR":
        if leap:
            raise InvalidBirth("INVALID_LEAP_MONTH")
        try:
            return date(year, month, day)
        except ValueError:
            raise InvalidBirth("INVALID_DATE") from None
    if calendar != "LUNAR" or not converter.setLunarDate(year, month, day, leap):
        raise InvalidBirth("INVALID_LUNAR_DATE")
    result = date(converter.solarYear, converter.solarMonth, converter.solarDay)
    if lunar_date(result) != (year, month, day, leap):
        raise InvalidBirth("INVALID_LUNAR_DATE")
    return result


def lunar_date(day):
    c = KoreanLunarCalendar()
    if not c.setSolarDate(day.year, day.month, day.day):
        raise InvalidBirth("INVALID_DATE")
    return c.lunarYear, c.lunarMonth, c.lunarDay, c.isIntercalation


def resolve_local(local: datetime):
    candidates = set()
    for fold in (0, 1):
        stamp = local.replace(tzinfo=SEOUL, fold=fold).astimezone(UTC)
        if stamp.astimezone(SEOUL).replace(tzinfo=None) == local:
            candidates.add(stamp)
    if len(candidates) != 1:
        raise InvalidBirth("AMBIGUOUS_TIME" if candidates else "NONEXISTENT_TIME")
    return candidates.pop()
