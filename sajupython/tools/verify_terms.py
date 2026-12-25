"""Offline DE421 comparison. Run from sajupython with verification dependencies."""
import argparse
import hashlib
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from statistics import mean
from time import perf_counter

import psutil
import skyfield_data
from lunar_python import Solar
from skyfield import almanac, almanac_east_asia as almanac_ea
from skyfield.api import load, load_file

NAMES = "小寒 立春 惊蛰 清明 立夏 芒种 小暑 立秋 白露 寒露 立冬 大雪".split()
CST = timezone(timedelta(hours=8))
KST = timezone(timedelta(hours=9))


def lunar(year):
    table = Solar.fromYmd(year, 6, 1).getLunar().getJieQiTable()
    return [datetime.fromisoformat(table[k].toYmdHms()).replace(tzinfo=CST)
            .astimezone(UTC) for k in NAMES]


def sky(year, ts, terms):
    t, indices = almanac.find_discrete(ts.utc(year), ts.utc(year + 1), terms)
    # January's minor cold is 285 degrees (index 19).
    assert list(indices[::2]) == [(19 + 2 * i) % 24 for i in range(12)]
    return [v.replace(microsecond=0) + timedelta(seconds=v.microsecond >= 500000)
            for v in t[::2].utc_datetime()]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    bsp = Path(skyfield_data.__file__).parent / 'data/de421.bsp'
    print(bsp.stat().st_size, hashlib.sha256(bsp.read_bytes()).hexdigest())
    ts = load.timescale(builtin=True)
    eph = load_file(str(bsp))
    terms = almanac_ea.solar_terms(eph)
    values, offsets = [], []
    start = perf_counter()
    for year in range(1900, 2031):
        actual = sky(year, ts, terms)
        other = lunar(year)
        values.extend(actual)
        offsets.extend(int((b - a).total_seconds()) for a, b in zip(actual, other, strict=True))
        if year == 2024:
            for a, b in zip(actual, other):
                print(a.astimezone(KST), b.astimezone(KST))
    errors = list(map(abs, offsets))
    print(len(values), max(errors), mean(errors), errors.index(max(errors)),
          perf_counter() - start, psutil.Process().memory_info().rss)
    disputed = [d for d, s in zip(values, offsets)
                if d.minute != (d + timedelta(seconds=s)).minute]
    print("different minutes", len(disputed), disputed[:2])
    data = ''.join(f'{d.isoformat()} {s}\n' for d, s in zip(values, offsets, strict=True))
    path = Path('saju/terms.txt')
    if args.write:
        path.parent.mkdir(exist_ok=True)
        path.write_text(data, encoding='ascii', newline='\n')
    elif path.read_text(encoding='ascii') != data:
        raise ValueError('Unexpected term table')


if __name__ == '__main__':
    main()
