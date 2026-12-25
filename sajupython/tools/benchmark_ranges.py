"""Local warm Spring -> FastAPI benchmark. Pass port and both process IDs."""
import asyncio
import math
import statistics
import sys
from time import perf_counter

import httpx
import psutil


def sample(i):
    mode, band = [("UNKNOWN", None), ("RANGE", "AFTERNOON"), ("EXACT", None),
                  ("UNKNOWN", None), ("RANGE", "DAWN")][i % 5]
    y, m, d = [(2024, 2, 4), (2024, 3, 5), (2024, 2, 10),
               (2023, 2, 1), (1988, 10, 9)][i % 5]
    birth = dict(calendar="LUNAR" if y == 2023 else "SOLAR", leapMonth=y == 2023,
                 date=dict(year=y, month=m, day=d), timeZone="Asia/Seoul",
                 directionBasis="MALE", birthTime="12:00" if mode == "EXACT" else None)
    return dict(birth=birth, timeMode=mode, timeBand=band)


async def main(port, *pids):
    processes = [psutil.Process(int(pid)) for pid in pids]
    async with httpx.AsyncClient(base_url=f"http://127.0.0.1:{port}", trust_env=False) as client:
        async def run(i):
            start = perf_counter()
            try:
                payload = sample(i)
                if focused:
                    payload["interests"] = ["CAREER", "GROWTH"]
                if named:
                    payload["name"] = {"hangul": "김민수"}
                response = await client.post("/api/v2/analyses", json=payload)
                response.raise_for_status()
                result = response.json()
                assert (result["timeAnalysis"] is None) == (i % 5 == 2)
                assert (result.get("nameAnalysis") is not None) == named
                assert result["interests"] == payload.get("interests", ["LIFE"])
                return (perf_counter() - start) * 1000, len(response.content)
            except (httpx.HTTPError, KeyError, ValueError, AssertionError):
                return None

        named = "--name" in sys.argv
        focused = "--interests" in sys.argv
        for i in range(10):
            assert await run(i), i
        for n in (1, 2, 10):
            values = []
            rss = []

            async def monitor():
                while True:
                    rss.append([p.memory_info().rss / 2**20 for p in processes])
                    await asyncio.sleep(.01)

            task = asyncio.create_task(monitor())
            for i in range(0, 100, n):
                values.extend(await asyncio.gather(*(run(i + j) for j in range(n))))
            task.cancel()
            good = [v for v in values if v]
            print(n, "errors", 100 - len(good), "peak RSS MiB", list(map(max, zip(*rss))))
            if good:
                ms, sizes = zip(*good)
                print("p50/p95 ms", statistics.median(ms), sorted(ms)[math.ceil(.95 * len(ms)) - 1],
                      "bytes min/median/max", min(sizes), statistics.median(sizes), max(sizes))


if __name__ == "__main__":
    asyncio.run(main(*(arg for arg in sys.argv[1:] if arg not in ("--name", "--interests"))))
