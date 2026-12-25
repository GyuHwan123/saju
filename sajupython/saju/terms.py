from bisect import bisect_left, bisect_right
from datetime import datetime, timedelta
from pathlib import Path

from .calendar_kr import SEOUL

_rows = [row.split() for row in
         Path(__file__).with_name("terms.txt").read_text("ascii").splitlines()]
TERMS = tuple(datetime.fromisoformat(stamp) for stamp, _ in _rows)
CHECK = tuple(t + timedelta(seconds=int(row[1])) for t, row in zip(TERMS, _rows))
del _rows
if len(TERMS) != 131 * 12 or any(
    (v.year, v.month) != (1900 + i // 12, i % 12 + 1)
    for i, v in enumerate(TERMS)
):
    raise RuntimeError("Invalid solar term data")

EARLY = tuple(map(min, TERMS, CHECK))
LATE = tuple(map(max, TERMS, CHECK))
EARLY_DATES = tuple(t.astimezone(SEOUL).date() for t in EARLY)
LATE_DATES = tuple(t.astimezone(SEOUL).date() for t in LATE)


def year_month(index):
    return 1900 + (index - 1) // 12, (index - 1) % 12


def interval(day, start, end, as_of):
    if start is None:
        # Whole local date, even when midnight is skipped.
        first = bisect_left(LATE_DATES, day) - 1
        last = min(bisect_right(EARLY_DATES, day), bisect_right(EARLY, as_of)) - 1
        return first, last
    return bisect_right(LATE, start) - 1, bisect_left(EARLY, end) - 1


def solar_year(instant):
    first = year_month(bisect_right(LATE, instant) - 1)[0]
    last = year_month(bisect_right(EARLY, instant) - 1)[0]
    return first if first == last else None
