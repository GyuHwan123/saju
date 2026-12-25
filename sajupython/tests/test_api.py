import asyncio
from copy import deepcopy

import httpx
import pytest

from saju.api import app

PATH = "/internal/v1/calculate"
BASE = {
    "birth": {"calendar": "LUNAR", "date": {"year": 2023, "month": 2, "day": 1},
              "birthTime": "12:00", "timeZone": "Asia/Seoul", "leapMonth": True,
              "directionBasis": "FEMALE"},
    "rulesVersion": "v1", "asOf": "2026-12-25T00:00:00Z"
}


async def send(*requests):
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                 base_url="http://local") as client:
        return await asyncio.gather(*(client.post(PATH, json=r) for r in requests))


def test_concurrent():
    normal = deepcopy(BASE)
    normal["birth"]["leapMonth"] = False
    unknown = deepcopy(BASE)
    unknown["birth"]["birthTime"] = None
    bad = deepcopy(BASE)
    bad["birth"]["date"]["month"] = 3
    inputs = [BASE, normal, unknown, bad]
    refs = [asyncio.run(send(r))[0].json() for r in inputs]
    assert refs[0]["pillars"]["day"] == {"stem": "기", "branch": "묘"}
    assert refs[1]["pillars"]["day"] == {"stem": "기", "branch": "유"}
    assert refs[2]["pillars"]["hour"] is None
    assert refs[3]["code"] == "INVALID_LUNAR_DATE"
    for i, r in enumerate(asyncio.run(send(*(inputs * 16)))):
        assert r.headers["cache-control"] == "no-store"
        assert r.status_code == (422 if i % 4 == 3 else 200)
        assert r.json() == refs[i % 4]


@pytest.mark.parametrize("key,value", [
    ("rulesVersion", "v2"), ("asOf", 123), ("asOf", "2025-10-01T00:00:00"),
    ("asOf", "2023-01-01T00:00:00Z"), ("asOf", "2031-01-01T00:00:00Z"),
    ("birthTime", "24:00"), ("birthTime", "14:60"), ("birthTime", "9:00"),
    ("timeZone", "UTC"), ("calendar", "SOLAR"), ("leapMonth", 1),
    ("directionBasis", "UNKNOWN"), ("name", "sensitive"),
    ("date", {"year": 2023, "month": True, "day": 1}),
])
def test_errors(key, value):
    payload = deepcopy(BASE)
    (payload if key in BASE else payload["birth"])[key] = value
    result = asyncio.run(send(payload))[0]
    assert result.status_code == 422
    assert set(result.json()) == {"code", "message"}
    assert "sensitive" not in result.text


def test_contract():
    responses = asyncio.run(send(BASE, {}, {"birth": BASE["birth"]}))
    assert [v.status_code for v in responses] == [200, 422, 422]
    assert set(responses[0].json()) == {
        "rulesVersion", "asOf", "pillars", "elements", "tenGods",
        "annualLuck", "luckCycles", "warnings"
    }
    assert set(app.openapi()["paths"][PATH]) == {"post"}



def test_v2_contract():
    async def post(**changes):
        payload = dict(BASE, timeMode="EXACT", timeBand=None)
        payload.update(changes)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url="http://local") as client:
            return await client.post("/internal/v2/calculate", json=payload)

    exact = asyncio.run(post())
    assert exact.json() == {"chart": asyncio.run(send(BASE))[0].json(), "timeAnalysis": None}
    unknown = dict(BASE["birth"], birthTime=None)
    for bad in [dict(timeMode="UNKNOWN"), dict(timeMode="RANGE", birth=unknown),
                dict(timeBand="DAWN"), dict(birth=unknown), dict(timeMode="OTHER"),
                dict(birth=dict(unknown, date=dict(year=2023, month=3, day=1)), timeMode="UNKNOWN")]:
        assert asyncio.run(post(**bad)).status_code == 422
    result = asyncio.run(post(timeMode="RANGE", timeBand="DAWN", birth=unknown))
    assert result.headers["cache-control"] == "no-store"
    assert result.json()["timeAnalysis"]["common"]["day"]["pillar"] == {"stem": "기", "branch": "묘"}
