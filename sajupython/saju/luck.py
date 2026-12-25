from calendar import monthrange
from datetime import date, timedelta

from .pillars import cycle, god
from .terms import EARLY, LATE, solar_year


def annual(day_index, as_of):
    year = solar_year(as_of)
    if year is None:
        return None
    pillar = cycle(year - 4)
    return dict(year=year, **pillar, tenGod=god(day_index, pillar["stem"]))


def start_months(delta):
    # Three days correspond to 12 months. Half a month rounds up.
    return (delta + timedelta(hours=3)) // timedelta(hours=6)


def cycle_date(birth: date, age_months: int) -> date:
    """Resolve a returned month offset from birth, never from a clamped date."""
    year, month = divmod(birth.month - 1 + age_months, 12)
    year += birth.year
    month += 1
    return date(year, month, min(birth.day, monthrange(year, month)[1]))


def is_forward(year, basis):
    return (year % 2 == 0) == (basis == "MALE")


def cycles(year, month, index, start, end, basis, warnings):
    if basis == "OMIT":
        warnings.append("DIRECTION_OMITTED")
        return []
    if start is None or month is None:
        return []
    forward = is_forward(year, basis)
    step = 1 if forward else -1
    target_index = index + int(forward)
    if forward and start == LATE[index]:
        # At the exact term distance is zero, immediately afterwards
        # the next term applies. A minute input cannot distinguish these.
        warnings.append("LUCK_AMBIGUOUS")
        return []
    starts = {start_months(abs(target - instant))
              for target in (EARLY[target_index], LATE[target_index])
              for instant in (start, end - timedelta(microseconds=1))}
    if len(starts) != 1:
        warnings.append("LUCK_AMBIGUOUS")
        return []
    first = starts.pop()
    return [dict(startAgeMonths=first + 120 * i,
                 endAgeMonthsExclusive=first + 120 * (i + 1),
                 **cycle(month + step * (i + 1))) for i in range(8)]
