"""Summarize real instants compatible with a Seoul civil time window."""
from datetime import UTC, datetime, time, timedelta

from .calendar_kr import SEOUL, InvalidBirth
from .engine import calculate_with_day
from .luck import is_forward, start_months
from .pillars import analyze, cycle, day_index, hour_pair, month_index
from .terms import EARLY, LATE, interval, year_month

BANDS = ("DAWN", "MORNING", "AFTERNOON", "EVENING")
TICK = timedelta(microseconds=1)
HOUR = timedelta(hours=1)
MINUTE = timedelta(minutes=1)


def offset(stamp):
    return stamp.astimezone(SEOUL).utcoffset()


def windows(day, band, as_of, warnings):
    # Project constant-offset UTC spans onto a naive local axis. The pinned
    # Seoul transitions are separated by more than an hour, including 1908.
    lo = datetime.combine(day, time.min) + (6 * BANDS.index(band) if band else 0) * HOUR
    hi = lo + (6 if band else 24) * HOUR
    start = lo.replace(tzinfo=UTC) - 12 * HOUR
    stop = hi.replace(tzinfo=UTC)
    spans = []
    previous = start
    delta = offset(start)
    while previous < stop:
        probe = previous + HOUR
        if offset(probe) != delta:
            left, right = previous, probe
            while right - left > TICK:
                middle = left + (right - left) // 2
                if offset(middle) == delta:
                    left = middle
                else:
                    right = middle
            spans.append((start, right, delta))
            start, delta = right, offset(right)
        previous = probe
    spans.append((start, stop, delta))
    cursor = lo
    for a, b, delta in spans:
        first = max(lo, a.replace(tzinfo=None) + delta)
        last = min(hi, b.replace(tzinfo=None) + delta)
        if last <= first:
            continue
        if first != cursor:
            warnings.add("GAP" if first > cursor else "OVERLAP")
        cursor = last
        a = (first - delta).replace(tzinfo=UTC)
        b = (last - delta).replace(tzinfo=UTC)
        if b > as_of + TICK:
            warnings.add("PARTIAL_DAY")
            b = as_of + TICK
        if a < b:
            yield a, b, delta
    if cursor < hi:
        warnings.add("GAP")


def starts(index, forward, a, b):
    # a..b inclusive, conditioned on current term <= birth < next term.
    target = index + int(forward)
    if forward:
        low = max(TICK, EARLY[target] - b)
        high = LATE[target] - a
        if a <= LATE[index] and b >= EARLY[index]:
            yield 0  # exact coincidence with this term
    else:
        low = max(timedelta(), a - LATE[target])
        high = b - EARLY[target]
    yield from range(start_months(low), start_months(high) + 1)


def clock(local, day):
    if local.date() != day:
        return "24:00"
    return local.time().isoformat(timespec="minutes" if not (local.second or local.microsecond)
                                  else "auto")


def summarize(birth, as_of, version, mode, band, *, reference=False, detailed=False):
    if (mode == "EXACT") != (birth["birthTime"] is not None) or (mode == "RANGE") != (band is not None):
        raise InvalidBirth("INVALID_TIME_MODE")
    chart, day = calculate_with_day(birth, as_of, version)
    if detailed:
        from .features import Evidence
        evidence = Evidence(day, chart, birth["directionBasis"], reference)
    if mode == "EXACT":
        result = dict(chart=chart, timeAnalysis=None)
        if detailed:
            evidence.exact()
            result.update(evidence.build())
        return result

    d = day_index(day)
    basis = birth["directionBasis"]
    warnings = set()
    unresolved = set()
    options = {key: {} for key in chart["pillars"]}
    limits = {}
    directions = set()
    ages = set()
    for start, end, delta in windows(day, band, as_of, warnings):
        while start < end:
            local = start.replace(tzinfo=None) + delta
            # Hour pillars are constant for a civil hour. Term intersections
            # and rounded age ranges below are evaluated over the entire span.
            step = MINUTE if reference else HOUR
            elapsed = local - datetime.combine(day, time.min)
            finish = min(end, start + step - elapsed % step)
            left, right = interval(day, start, finish, as_of)
            if left != right:
                unresolved.add("TERM_BOUNDARY")
            for index in range(left, right + 1):
                a = max(start, EARLY[index])
                b = min(finish, LATE[index + 1]) - TICK
                year, month = year_month(index)
                pillars = dict(year=cycle(year - 4), month=cycle(month_index(year, month)),
                               day=cycle(d), hour=hour_pair(d, local.hour))
                counts, gods = analyze(pillars, d)
                for key, count in counts.items():
                    if key != "total":
                        bounds = limits.setdefault(key, dict(min=count, max=count))
                        bounds["min"] = min(bounds["min"], count)
                        bounds["max"] = max(bounds["max"], count)
                for key, pair in pillars.items():
                    item = options[key].setdefault((pair["stem"], pair["branch"]),
                                                   dict(pillar=pair, tenGods=gods[key], windows=[]))
                    runs = item["windows"]
                    if runs and runs[-1][1] == a and runs[-1][2] == delta:
                        runs[-1][1] = b + TICK
                    else:
                        runs.append([a, b + TICK, delta])
                direction, months = None, ()
                if basis != "OMIT":
                    forward = is_forward(year, basis)
                    direction = "FORWARD" if forward else "REVERSE"
                    directions.add(direction)
                    months = tuple(starts(index, forward, a, b))
                    ages.update(months)
                if detailed:
                    evidence.add(pillars, direction, months)
            start = finish
    if not limits:
        raise InvalidBirth("FUTURE_BIRTH" if "PARTIAL_DAY" in warnings else "NO_VALID_LOCAL_TIME")

    common, conditional = {}, {}
    for key, values in options.items():
        if len(values) == 1:
            item = next(iter(values.values()))
            common[key] = dict(pillar=item["pillar"], tenGods=item["tenGods"])
        else:
            conditional[key] = list(values.values())
            for item in values.values():
                item["windows"] = [
                    dict(start=clock(a.replace(tzinfo=None) + delta, day),
                         end=clock(b.replace(tzinfo=None) + delta, day),
                         offsetSeconds=int(delta.total_seconds()))
                    for a, b, delta in item["windows"]]
    if basis == "OMIT":
        unresolved.add("DIRECTION_OMITTED")
    if len(ages) > 1:
        unresolved.add("LUCK_START")
    if len(directions) > 1:
        unresolved.add("LUCK_DIRECTION")
    if not chart["annualLuck"]:
        unresolved.add("ANNUAL_AMBIGUOUS")
    result = dict(chart=chart, timeAnalysis=dict(
        mode=mode, band=band, coverageWarnings=sorted(warnings),
        common=common, conditional=conditional, unresolved=sorted(unresolved),
        elementsByType=limits, directions=sorted(directions), startAgeMonthsOptions=sorted(ages)))
    if detailed:
        result.update(evidence.build())
    return result
