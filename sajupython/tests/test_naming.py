import asyncio
import unicodedata

import httpx
import pytest

from saju.api import app
from saju.naming import BY_INITIAL, NameInput, initial, relation
from test_api import BASE


def post(mode="EXACT", **changes):
    async def send():
        payload = dict(BASE, timeMode=mode, timeBand="DAWN" if mode == "RANGE" else None)
        if mode != "EXACT":
            payload["birth"] = dict(BASE["birth"], birthTime=None)
        payload.update(changes)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url="http://local") as client:
            return await client.post("/internal/v2/details", json=payload)
    return asyncio.run(send())


def test_every_syllable():
    initials = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
    expected = dict(zip(initials, ("wood wood fire fire fire fire water water water "
                                   "metal metal earth metal metal metal wood fire water earth").split()))
    assert BY_INITIAL == expected
    for code in range(0xAC00, 0xD7A4):
        c = chr(code)
        parts = unicodedata.normalize("NFD", c)
        assert initial(c) == initials[ord(parts[0]) - 0x1100]
        assert NameInput(hangul=parts).hangul == c


def test_25_ordered_pairs():
    for left, generates, controls, controlled_by, generated_by in [
        ("wood", "fire", "earth", "metal", "water"),
        ("fire", "earth", "metal", "water", "wood"),
        ("earth", "metal", "water", "wood", "fire"),
        ("metal", "water", "wood", "fire", "earth"),
        ("water", "wood", "fire", "earth", "metal"),
    ]:
        assert [relation(left, right) for right in (left, generates, controls, controlled_by, generated_by)] == [
            "SAME", "GENERATES", "CONTROLS", "CONTROLLED_BY", "GENERATED_BY"]


@pytest.mark.parametrize("mode", ["EXACT", "RANGE", "UNKNOWN"])
def test_isolation_and_references(mode, caplog):
    base = post(mode).json()
    assert base == post(mode, name=None).json()
    assert base.pop("nameAnalysis") is None
    for raw in ("김민수", "까따빠싸짜아", "힣" * 10, "이"):
        res = post(mode, name={"hangul": unicodedata.normalize("NFD", raw)})
        assert res.status_code == 200
        result = res.json()
        assert result == post(mode, name={"hangul": raw}).json()
        info = result.pop("nameAnalysis")
        assert result == base and len(result["months"]) == 12
        assert raw not in res.text and raw not in caplog.text
        day = base["facts"][info["dayFactId"]]
        assert day["source"] == "day" and day["rule"] == "PILLAR" and day["status"] == "COMMON"
        assert info["dayElement"] == "earth"  # 기묘
        assert sum(info["elements"].values()) == len(raw)
        assert len(info["adjacent"]) == len(raw) - 1
        assert len(info["dayLinks"]) == len(info["syllables"]) == len(raw)
        for i, sound in enumerate(info["syllables"]):
            assert sound["id"] == f"N{i+1}" and sound["initial"] == initial(raw[i])
            assert info["dayLinks"][i] == dict(left=f"S{day['id']}", right=sound["id"],
                                               relation=relation("earth", sound["element"]))
            if i:
                assert info["adjacent"][i-1] == dict(left=f"N{i}", right=sound["id"],
                    relation=relation(info["syllables"][i-1]["element"], sound["element"]))


@pytest.mark.parametrize("name", ["", " ", " 김", "김 민수", "김민수\n", "金", "ㄱ", "ᄀ", "abc", "김1",
                                   "김😀", "홍" * 11, "이\u200b름", 12, None])
def test_invalid(name, caplog):
    res = post(name={"hangul": name})
    assert res.status_code == 422 and res.json()["code"] == "INVALID_REQUEST"
    assert set(res.json()) == {"code", "message"}
    if isinstance(name, str) and len(name) > 1:
        assert name not in res.text + caplog.text


def test_bad_shape():
    for value in ("김민수", {}, {"hangul": "한", "hanja": "韓"}):
        assert post(name=value).status_code == 422
