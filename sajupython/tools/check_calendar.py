"""Exhaustive consistency check, not an independent accuracy oracle."""
from datetime import date, timedelta

from saju.calendar_kr import lunar_date, solar_date

start = date(1901, 1, 1)
count = (date(2030, 1, 1) - start).days
for i in range(count):
    day = start + timedelta(days=i)
    if solar_date("LUNAR", *lunar_date(day)) != day:
        raise ValueError(day)
print(count, "round trips")
