from datetime import datetime, UTC, timedelta
from itertools import combinations

import pytest

from saju.api import DetailedResult
from saju.features import Evidence, HIDDEN, month_segments, relations
from saju.pillars import BRANCHES, MAIN, STEMS, god
from saju.terms import EARLY, LATE
from saju.time_candidates import summarize
from test_ranges import NOW, birth


def reading(day, band=None, clock=None, basis="MALE", now=NOW, reference=False):
    data = birth(day, clock)
    data["directionBasis"] = basis
    mode = "EXACT" if clock else "RANGE" if band else "UNKNOWN"
    result = summarize(data, now, "v1", mode, band, detailed=True, reference=reference)
    DetailedResult(**result)
    return result


def test_hidden_and_gods():
    assert list(HIDDEN.items()) == list(zip("자축인묘진사오미신유술해",
        "계 기계신 갑병무 을 무을계 병경무 정기 기정을 경임무 신 무신정 임갑".split()))
    assert "".join(HIDDEN[b][0] for b in BRANCHES) == MAIN
    for day in range(10):
        expected = "비견 겁재 식신 상관 편재 정재 편관 정관 편인 정인".split()
        for i in range(10):
            assert god(day, STEMS[((day // 2 * 2 + i) % 10) ^ (day % 2)]) == expected[i]
        e = Evidence(datetime(2024, 2, 10).date() + timedelta(days=day), {}, "OMIT")
        for branch in BRANCHES:
            assert [(a[2][1], a[3]) for a in e.natal([("day", "갑" + branch)]) if a[0] != "PILLAR"] == [
                (stem, god(day, stem)) for stem in HIDDEN[branch]]


def test_all_pairs_and_reversal():
    for alphabet, kind, expected in [
        (STEMS, "STEM_JOIN", "갑기 을경 병신 정임 무계"),
        (BRANCHES, "BRANCH_JOIN", "자축 인해 묘술 진유 사신 오미"),
        (BRANCHES, "CLASH", "자오 축미 인신 묘유 진술 사해")]:
        found = []
        for x, y in combinations(alphabet, 2):
            for a, b in ((x, y), (y, x)):
                count = sum(rule == kind for rule, _ in relations(a * 2, b * 2))
                assert count in (0, 1)
                assert count == int(x + y in expected.split())
            if count:
                found.append(x + y)
        assert found == expected.split()
    assert not list(relations("갑자", "갑자"))


@pytest.mark.parametrize("day,band", [("2024-02-04", None), ("1988-10-09", "DAWN"),
                                      ("2024-03-05", "MORNING"), ("1988-05-08", None),
                                      ("2026-12-25", None), ("1908-04-01", None)])
def test_reference_and_ids(day, band):
    result = reading(day, band)
    assert result == reading(day, band, reference=True)
    facts = result["facts"]
    assert [f["id"] for f in facts] == list(range(len(facts)))
    for m in result["months"]:
        for s in m["segments"]:
            assert all(facts[i]["source"].endswith("monthly") for i in s["factIds"])
    for path in result["cycleAnalysis"]["routes"]:
        assert len(path["periods"]) == 8
        for ids in path["periods"]:
            assert all(facts[i]["source"].endswith("cycle") for i in ids)
    assert result["chart"] == summarize(birth(day), NOW, "v1",
                                         "RANGE" if band else "UNKNOWN", band)["chart"]


def test_joint_age_and_direction():
    result = reading("2024-02-04")
    paths = result["cycleAnalysis"]["routes"]
    assert {(p["direction"], p["monthPillar"]) for p in paths} == {
        ("FORWARD", "병인"), ("REVERSE", "을축")}
    assert not any(p["direction"] == "REVERSE" and 0 in p["starts"] for p in paths)
    assert all(f["status"] == "CONDITIONAL" for f in result["facts"]
               if f["source"] in ("year", "month", "hour", "cycle"))
    assert any(f["status"] == "COMMON" for f in result["facts"] if f["source"] == "day")
    assert reading("2024-02-04", "MORNING")["cycleAnalysis"]["routes"][0]["direction"] == "REVERSE"


def test_boundaries_and_omit():
    result = reading("2024-02-04", clock="17:27")
    assert result["cycleAnalysis"]["status"] == "UNKNOWN"
    assert any(f["source"] == "month" and f["status"] == "UNKNOWN" for f in result["facts"])
    result = reading("2024-02-10", clock="12:00", basis="OMIT")
    assert result["cycleAnalysis"]["status"] == "OMITTED"
    assert result["chart"]["elements"]["total"] == 8
    idx = (2024 - 1900) * 12 + 1
    if EARLY[idx] < LATE[idx]:
        now = EARLY[idx]
        data = reading("2023-01-01", now=now)
        assert any(f["source"] == "annual" and f["status"] == "UNKNOWN" for f in data["facts"])


def test_term_year_and_months():
    for y in (1901, 2024, 2026, 2029):
        last = None
        for n, segments in month_segments(y, datetime(1900, 1, 1, tzinfo=UTC).date()):
            idx = (y - 1900) * 12 + n - 1
            assert segments[0][1:] == (EARLY[idx], idx - 1)
            assert segments[-1][0] == LATE[idx] and segments[-1][-1] == idx
            for a, b, i in segments:
                assert a < b and (last is None or last == a)
                last = b
                if i is None:
                    assert (a, b) == (EARLY[idx], LATE[idx])
    result = reading("2023-01-01", now=datetime(2024, 3, 1, tzinfo=UTC))
    assert [result["facts"][s["factIds"][0]]["value"] for s in result["months"][1]["segments"]
            if result["facts"][s["factIds"][0]]["rule"] == "TRANSIT"] == ["을축", "병인"]
