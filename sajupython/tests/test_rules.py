from datetime import UTC, date, datetime, timedelta

import pytest

from saju.calendar_kr import SEOUL, InvalidBirth, lunar_date, resolve_local, solar_date
from saju.engine import calculate
from saju.luck import annual, cycle_date, start_months
from saju.pillars import STEMS, cycle, day_index, god, hour_pair
from saju.terms import EARLY, LATE, TERMS, interval

AS_OF = datetime(2026, 12, 25, tzinfo=UTC)


def chart(day, clock="12:00", basis="MALE", as_of=AS_OF):
    return calculate(dict(calendar="SOLAR", leapMonth=False, directionBasis=basis,
                          date=dict(year=day.year, month=day.month, day=day.day),
                          birthTime=clock, timeZone="Asia/Seoul"), as_of, "v1")


@pytest.mark.parametrize("day,lunar,name", [
    (date(2023, 2, 20), (2023, 2, 1, False), "기유"),
    (date(2023, 3, 22), (2023, 2, 1, True), "기묘"),
    (date(2024, 2, 10), (2024, 1, 1, False), "갑진"),
    (date(2026, 12, 1), (2026, 10, 23, False), "기유"),
    (date(2026, 12, 2), (2026, 10, 24, False), "경술"),
])
def test_kasi(day, lunar, name):
    assert solar_date("LUNAR", *lunar) == day
    assert lunar_date(day) == lunar
    assert cycle(day_index(day)) == dict(stem=name[0], branch=name[1])


def test_dates():
    assert solar_date("SOLAR", 2000, 2, 29, False) == date(2000, 2, 29)
    assert solar_date("LUNAR", 2023, 2, 30, False) == date(2023, 3, 21)
    for args in [("SOLAR", 1900, 2, 29, False), ("SOLAR", 2025, 2, 29, False),
                 ("LUNAR", 2023, 2, 30, True), ("LUNAR", 2023, 3, 1, True)]:
        with pytest.raises(InvalidBirth):
            solar_date(*args)
    assert chart(date(1901, 1, 1))["elements"]["total"] == 8
    for day in [date(1900, 12, 31), date(2026, 12, 25)]:
        with pytest.raises(InvalidBirth):
            chart(day)


def test_historical_clocks():
    with pytest.raises(InvalidBirth, match="NONEXISTENT"):
        resolve_local(datetime(1988, 5, 8, 2, 30))
    with pytest.raises(InvalidBirth, match="AMBIGUOUS"):
        resolve_local(datetime(1988, 10, 9, 2, 30))
    assert resolve_local(datetime(1960, 1, 1, 9)).minute == 30


@pytest.mark.parametrize("month,stamp", list(enumerate([
    "06 05:49", "04 17:27", "05 11:23", "04 16:02", "05 09:10", "05 13:10",
    "06 23:20", "07 09:09", "07 12:11", "08 04:00", "07 07:20", "07 00:17"
], 1)))
def test_terms(month, stamp):
    i = (2024 - 1900) * 12 + month - 1
    t = TERMS[i]
    local = t.astimezone(SEOUL)
    assert (local + timedelta(seconds=30)).strftime("%d %H:%M") == stamp
    for point, expected in [(EARLY[i] - timedelta(seconds=1), i - 1),
                            (LATE[i], i), (LATE[i] + timedelta(seconds=1), i)]:
        assert interval(local.date(), point, point + timedelta(seconds=1), AS_OF) == (expected, expected)
    before, during, after = [
        chart(local.date(), (local + timedelta(minutes=m)).strftime("%H:%M"))
        for m in (-1, 0, 1)
    ]
    assert before["pillars"]["month"] != after["pillars"]["month"]
    assert after["pillars"]["month"]["branch"] == "축인묘진사오미신유술해자"[month - 1]
    assert during["pillars"]["month"] is None
    assert (during["pillars"]["year"] is None) == (month == 2)
    assert "TERM_AMBIGUOUS" in during["warnings"]
    assert not during["luckCycles"]


def test_annual():
    t = datetime(2024, 2, 4, 8, 27, 8, tzinfo=UTC)
    assert annual(0, t - timedelta(seconds=2))["year"] == 2023
    assert annual(0, t - timedelta(seconds=1)) is None
    assert annual(0, t) == dict(year=2024, stem="갑", branch="진", tenGod="비견")
    assert annual(0, datetime(2025, 1, 1, tzinfo=UTC))["year"] == 2024


def test_kasi_2026():
    expected = ["05 17:23", "04 05:02", "05 22:59", "05 03:40", "05 20:49", "06 00:48",
                "07 10:57", "07 20:43", "07 23:41", "08 15:29", "07 18:52", "07 11:53"]
    assert [(t.astimezone(SEOUL) + timedelta(seconds=30)).strftime("%d %H:%M")
            for t in TERMS if t.year == 2026] == expected


def test_historical_disagreement_is_not_resolved_by_guessing():
    # The two independent estimates straddle a local minute in 1901.
    early, late = EARLY[12].astimezone(SEOUL), LATE[12].astimezone(SEOUL)
    assert early.minute != late.minute
    for t in (early, late):
        c = chart(t.date(), t.strftime("%H:%M"))
        assert c["pillars"]["month"] is None and not c["luckCycles"]


def test_as_of_cutoff():
    day = date(2024, 2, 4)
    before = datetime(2024, 2, 4, 8, 27, 6, tzinfo=UTC)
    assert chart(day, None, as_of=before)["pillars"]["year"] == dict(stem="계", branch="묘")
    c = chart(day, None, as_of=before + timedelta(seconds=1))
    assert c["annualLuck"] is None and "ANNUAL_AMBIGUOUS" in c["warnings"]
    assert chart(date(1901, 1, 1), None,
                 as_of=datetime(1900, 12, 31, 16, tzinfo=UTC))["annualLuck"]["year"] == 1900


def test_every_term_and_leap_day():
    assert chart(date(2000, 2, 29))["elements"]["total"] == 8
    for i in range(12, len(TERMS) - 12):
        before = EARLY[i] - timedelta(minutes=1)
        after = LATE[i]
        assert interval(None, before, EARLY[i], AS_OF) == (i - 1, i - 1)
        assert interval(None, after, after + timedelta(minutes=1), AS_OF) == (i, i)


def test_hours():
    for h, branch in enumerate("자축축인인묘묘진진사사오오미미신신유유술술해해자"):
        assert hour_pair(0, h)["branch"] == branch
    day = date(2024, 2, 10)
    assert chart(day, "22:59")["pillars"]["hour"]["branch"] == "해"
    assert chart(day, "23:00")["pillars"] == chart(day, "23:59")["pillars"]
    next_day = chart(date(2024, 2, 11), "00:00")["pillars"]
    assert next_day["hour"] == dict(stem="병", branch="자")
    assert next_day["day"] == dict(stem="을", branch="사")
    assert chart(day, "00:59")["pillars"]["hour"] == dict(stem="갑", branch="자")
    assert chart(day, "01:00")["pillars"]["hour"] == dict(stem="을", branch="축")


def test_missing():
    c = chart(date(2024, 2, 4), None)
    assert c["elements"]["total"] == 2
    assert c["warnings"] == ["UNKNOWN_TIME", "TERM_AMBIGUOUS"]
    assert c["tenGods"]["hour"] is None and not c["luckCycles"]
    assert chart(date(2024, 2, 10), None)["elements"]["total"] == 6
    assert chart(date(2024, 2, 10), basis="OMIT")["luckCycles"] == []


def test_relationships():
    expected = "비견 겁재 식신 상관 편재 정재 편관 정관 편인 정인".split()
    for i in range(10):
        row = [god(i, s) for s in STEMS]
        order = STEMS[i // 2 * 2:] + STEMS[:i // 2 * 2]
        assert [row[STEMS.index(s)] for s in order] == (
            expected if i % 2 == 0 else [expected[j ^ 1] for j in range(10)])
    c = chart(date(2024, 2, 10))
    assert c["elements"] == dict(wood=3, fire=2, earth=2, metal=1, water=0, total=8)
    assert c["tenGods"]["hour"] == dict(stem="편관", branch="상관")


def test_luck():
    for basis, first, name in [("MALE", 96, "정묘"), ("FEMALE", 23, "을축")]:
        values = chart(date(2024, 2, 10), basis=basis)["luckCycles"]
        assert len(values) == 8
        assert values[0] == dict(stem=name[0], branch=name[1], startAgeMonths=first,
                                 endAgeMonthsExclusive=first + 120)
        assert values[-1]["endAgeMonthsExclusive"] == first + 960
    assert start_months(timedelta(hours=3)) == 1
    assert start_months(timedelta(hours=3, seconds=-1)) == 0
    assert start_months(timedelta(0)) == 0
    assert chart(date(2023, 2, 20), basis="MALE")["luckCycles"][0]["branch"] == "축"
    assert "LUCK_AMBIGUOUS" in chart(date(2024, 2, 10), "14:22")["warnings"]


def test_cycle_dates_are_anchored_to_birth():
    birth = date(2023, 1, 31)
    assert cycle_date(birth, 1) == date(2023, 2, 28)
    assert cycle_date(birth, 13) == date(2024, 2, 29)
    assert cycle_date(birth, 14) == date(2024, 3, 31)
    assert cycle_date(date(2000, 2, 29), 120) == date(2010, 2, 28)
