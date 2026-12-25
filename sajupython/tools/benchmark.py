"""Run python -m tools.benchmark <calendar|lunar|sky|api> in separate processes."""
import asyncio
import statistics
import sys
import time
from pathlib import Path

import psutil

process = psutil.Process()


def report(values):
    print("n", len(values), "median/p95 ms", statistics.median(values),
          sorted(values)[(95 * len(values) - 1) // 100],
          "final RSS MiB", process.memory_info().rss / 2**20)


def sample(fn, n):
    values = []
    for i in range(n):
        start = time.perf_counter()
        fn(i)
        values.append(1000 * (time.perf_counter() - start))
    report(values)


async def bench_api():
    import httpx

    payload = {"birth": {"calendar": "LUNAR", "leapMonth": True,
                         "date": {"year": 2023, "month": 2, "day": 1},
                         "birthTime": "12:00", "directionBasis": "MALE",
                         "timeZone": "Asia/Seoul"},
               "rulesVersion": "v1", "asOf": "2026-12-25T00:00:00Z"}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                 base_url="http://test") as client:
        values = []
        for _ in range(501):
            start = time.perf_counter()
            r = await client.post("/internal/v1/calculate", json=payload)
            r.raise_for_status()
            values.append(1000 * (time.perf_counter() - start))
        print("first ms", values[0])
        report(values[1:])


if __name__ == "__main__":
    mode = sys.argv[1]
    start = time.perf_counter()
    if mode == "calendar":
        from korean_lunar_calendar import KoreanLunarCalendar
    elif mode == "lunar":
        from lunar_python import Solar
    elif mode == "sky":
        import skyfield_data
        from skyfield import almanac, almanac_east_asia
        from skyfield.api import load, load_file

        ts = load.timescale(builtin=True)
        kernel = load_file(str(Path(skyfield_data.__file__).parent / "data/de421.bsp"))
        terms = almanac_east_asia.solar_terms(kernel)
    elif mode == "api":
        from saju.api import app
    else:
        raise ValueError(mode)
    print(mode, "init ms", 1000 * (time.perf_counter() - start))
    if mode == "calendar":
        sample(lambda i: KoreanLunarCalendar().setSolarDate(1901 + i % 125, 6, 1), 500)
    elif mode == "lunar":
        sample(lambda i: Solar.fromYmd(1901 + i, 6, 1).getLunar().getJieQiTable(), 125)
    elif mode == "sky":
        sample(lambda i: almanac.find_discrete(ts.utc(1901 + i), ts.utc(1902 + i), terms), 125)
    else:
        asyncio.run(bench_api())
