from datetime import UTC, datetime

import pytest

from saju.calendar_kr import InvalidBirth
from saju.engine import calculate
from saju.time_candidates import BANDS, summarize

NOW = datetime(2026, 12, 25, 0, 30, tzinfo=UTC)


def birth(day, clock=None):
    y, m, d = map(int, day.split("-"))
    return dict(calendar="SOLAR", date=dict(year=y, month=m, day=d), leapMonth=False,
                birthTime=clock, directionBasis="MALE", timeZone="Asia/Seoul")


def summary(day, band=None, **kwargs):
    return summarize(birth(day), NOW, "v1", "RANGE" if band else "UNKNOWN",
                     band, **kwargs)["timeAnalysis"]


def options(result, key):
    items = result["conditional"].get(key) or [result["common"][key]]
    return {(tuple(item["pillar"].values()), tuple(item["tenGods"].values())) for item in items}


@pytest.mark.parametrize("day", ["2024-02-04", "2024-03-05", "1988-05-08",
                                  "1988-10-09", "1908-04-01", "2024-02-10"])
def test_union(day):
    whole = summary(day)
    bands = [summary(day, band) for band in BANDS]
    for key in ("year", "month", "day", "hour"):
        assert options(whole, key) == set.union(*(options(part, key) for part in bands))
    for key in ("directions", "startAgeMonthsOptions"):
        assert set(whole[key]) == set.union(*(set(part[key]) for part in bands))
    for key, bounds in whole["elementsByType"].items():
        assert bounds == {f: fn(p["elementsByType"][key][f] for p in bands)
                          for f, fn in (("min", min), ("max", max))}


def test_windows():
    dawn = summary("1988-10-09", "DAWN")
    assert "OVERLAP" in dawn["coverageWarnings"]
    ox = dawn["conditional"]["hour"][1]
    assert {w["offsetSeconds"] for w in ox["windows"]} == {32400, 36000}
    assert "GAP" in summary("1988-05-08")["coverageWarnings"]
    assert "GAP" in summary("1908-04-01")["coverageWarnings"]
    rat = summary("2024-02-10")["conditional"]["hour"][0]
    assert [(w["start"], w["end"]) for w in rat["windows"]] == [
        ("00:00", "01:00"), ("23:00", "24:00")]
    assert len(summary("2024-02-04")["directions"]) == 2
    assert "year" in summary("2024-03-05")["common"]
    assert "month" in summary("2024-03-05")["conditional"]


def test_today():
    result = summary("2026-12-25", "MORNING")
    assert "PARTIAL_DAY" in result["coverageWarnings"]
    assert result["conditional"]["hour"][-1]["windows"][-1]["end"] == "09:30:00.000001"
    with pytest.raises(InvalidBirth, match="FUTURE_BIRTH"):
        summary("2026-12-25", "EVENING")


@pytest.mark.parametrize("clock", ["00:00", "01:00", "17:27", "23:59"])
def test_exact(clock):
    data = birth("2024-02-04", clock)
    assert summarize(data, NOW, "v1", "EXACT", None) == {
        "chart": calculate(data, NOW, "v1"), "timeAnalysis": None}



@pytest.mark.parametrize("day", ["1901-01-01", "1908-04-01", "1912-01-01", "1954-03-20",
                                  "1961-08-10", "1988-05-08", "1988-10-09", "2024-01-06",
                                  "2024-02-04", "2024-03-05", "2024-02-29", "2026-12-25"])
def test_reference(day):
    assert summary(day) == summary(day, reference=True)


def test_minute_oracle():
    data = birth("2024-02-10")
    result = summary("2024-02-10")
    ages = set()
    for minute in range(1440):
        data["birthTime"] = f"{minute // 60:02}:{minute % 60:02}"
        chart = calculate(data, NOW, "v1")
        for key, pillar in chart["pillars"].items():
            assert (tuple(pillar.values()), tuple(chart["tenGods"][key].values())) in options(result, key)
        if chart["luckCycles"]:
            ages.add(chart["luckCycles"][0]["startAgeMonths"])
    assert sorted(ages) == result["startAgeMonthsOptions"]



@pytest.mark.parametrize("date,clock", [("1988-05-08", "02:30"), ("1988-10-09", "02:30")])
def test_exact_still_rejects_clock_changes(date, clock):
    with pytest.raises(InvalidBirth, match="NONEXISTENT_TIME|AMBIGUOUS_TIME"):
        summarize(birth(date, clock), NOW, "v1", "EXACT", None)


def test_term_split_and_rounded_month_boundaries():
    from datetime import timedelta
    from saju.terms import EARLY, LATE
    from saju.time_candidates import starts, TICK

    index = (2024 - 1900) * 12 + 1
    result = summary("2024-02-04", "AFTERNOON")
    before, after = result["conditional"]["month"]
    assert before["windows"][-1]["end"].startswith("17:27")
    assert after["windows"][0]["start"].startswith("17:27")
    assert "TERM_BOUNDARY" in result["unresolved"]
    assert "LUCK_DIRECTION" in result["unresolved"]
    boundary = EARLY[index] + timedelta(hours=3)
    assert set(starts(index, False, boundary - TICK, boundary)) == {0, 1}
    forward = LATE[index] - timedelta(hours=3)
    assert set(starts(index - 1, True, forward, forward + TICK)) == {0, 1}


def test_omitted_and_today_boundary():
    data = birth("2026-12-25")
    data["directionBasis"] = "OMIT"
    result = summarize(data, NOW, "v1", "UNKNOWN", None)["timeAnalysis"]
    assert not result["directions"] and not result["startAgeMonthsOptions"]
    assert result["unresolved"] == ["DIRECTION_OMITTED"]
    assert result == summarize(data, NOW, "v1", "UNKNOWN", None, reference=True)["timeAnalysis"]
