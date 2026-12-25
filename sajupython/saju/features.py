"""Interpretation v1: symbolic evidence only. No scoring or text generation."""
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
from itertools import combinations

from .calendar_kr import SEOUL
from .luck import is_forward
from .pillars import BRANCHES, STEMS, cycle, day_index, god, month_index
from .terms import EARLY, LATE, year_month

HIDDEN = dict(zip(BRANCHES, ("계", "기계신", "갑병무", "을", "무을계", "병경무",
                             "정기", "기정을", "경임무", "신", "무신정", "임갑"), strict=True))
PAIRS = (
    ("STEM_JOIN", 0, "갑기 을경 병신 정임 무계"),
    ("BRANCH_JOIN", 1, "자축 인해 묘술 진유 사신 오미"),
    ("CLASH", 1, "자오 축미 인신 묘유 진술 사해"),
)
LOOKUP = {(part, key): rule for rule, part, sequence in PAIRS
          for pair in sequence.split() for key in (pair, pair[::-1])}


def relations(left, right):
    for part in (0, 1):
        pair = left[part] + right[part]
        if rule := LOOKUP.get((part, pair)):
            yield rule, pair


def label(pair):
    return pair["stem"] + pair["branch"]


CYCLE_INDEX = {label(cycle(i)): i for i in range(60)}


def month_segments(year, born):
    """Partition civil months at both ends of the term uncertainty interval."""
    for number in range(1, 13):
        start = datetime(year, number, 1, tzinfo=SEOUL).astimezone(UTC)
        end = datetime(year + number // 12, number % 12 + 1, 1, tzinfo=SEOUL).astimezone(UTC)
        # No personal monthly interpretation before the first full day after birth.
        start = max(start, datetime.combine(born + timedelta(days=1), datetime.min.time(),
                                             tzinfo=SEOUL).astimezone(UTC))
        idx = (year - 1900) * 12 + number - 1
        segments = []
        for a, b, index in ((start, min(end, EARLY[idx]), idx - 1),
                            (max(start, EARLY[idx]), min(end, LATE[idx]), None),
                            (max(start, LATE[idx]), end, idx)):
            if a < b:
                segments.append((a, b, index))
        yield number, segments


class Evidence:
    def __init__(self, day, chart, basis, reference=False):
        self.day, self.chart, self.basis = day, chart, basis
        self.d = day_index(day)
        self.cases = set()
        self.routes = defaultdict(set)
        self.facts = []
        self.ids = {}
        self.reference = reference
        self.link_cache = {}
        self.position_counts = {}

    def add(self, pillars, direction, ages):
        case = tuple((key, label(p)) for key, p in pillars.items() if p)
        self.cases.add(case)
        for age in ages:
            self.routes[label(pillars["month"]), direction, age].add(case)

    def exact(self):
        pillars = self.chart["pillars"]
        if self.chart["luckCycles"]:
            forward = is_forward(STEMS.index(pillars["year"]["stem"]), self.basis)
            self.add(pillars, "FORWARD" if forward else "REVERSE",
                     [self.chart["luckCycles"][0]["startAgeMonths"]])
        else:
            self.add(pillars, None, ())

    def fact(self, rule, source, value="", ten_god=None, status="COMMON"):
        key = rule, source, value, ten_god, status
        if key not in self.ids:
            i = len(self.facts)
            self.ids[key] = i
            self.facts.append(dict(id=i, rule=rule, source=source, value=value,
                                   tenGod=ten_god, status=status))
        return self.ids[key]

    def natal(self, case):
        for pos, pair in case:
            yield "PILLAR", pos, pair, self.d_god(pair[0]) if pos != "day" else None
            for i, stem in enumerate(HIDDEN[pair[1]]):
                yield "MAIN" if i == 0 else "HIDDEN", pos, pair[1] + stem, self.d_god(stem)
        for (left, x), (right, y) in combinations(case, 2):
            for rule, value in relations(x, y):
                yield rule, left + "/" + right, value, None

    def d_god(self, stem):
        return god(self.d, stem)

    def collect(self, counts, total):
        return [self.fact(*key, status="COMMON" if count == total else "CONDITIONAL")
                for key, count in sorted(counts.items())]

    def transit(self, source, pair, cases, conditional=False):
        # Cross only with the birth charts actually belonging to this route.
        status = "CONDITIONAL" if conditional else "COMMON"
        root = self.fact("TRANSIT", source, pair, self.d_god(pair[0]), status)

        def links(group):
            if self.reference:
                return Counter((rule, pos + "/" + source, value, None)
                               for case in group for pos, natal in case
                               for rule, value in relations(natal, pair))
            # Reuse only single-position comparisons within this request.
            # Joint natal facts still go through complete cases in natal().
            group = frozenset(group)
            key = (source, pair, group)
            if key not in self.link_cache:
                if group not in self.position_counts:
                    self.position_counts[group] = Counter(item for case in group for item in case)
                counts = Counter()
                for (pos, natal), n in self.position_counts[group].items():
                    for rule, value in relations(natal, pair):
                        counts[rule, pos + "/" + source, value, None] += n
                self.link_cache[key] = counts
            return self.link_cache[key]

        counts = links(cases)
        if not conditional and cases != self.cases:
            all_counts = links(self.cases)
            counts = {key: all_counts[key] for key in counts}
        return [root, *self.collect(counts, len(self.cases) if not conditional else -1)]

    def months(self):
        year = self.chart["asOf"].astimezone(SEOUL).year
        result = []
        cache = {}
        for number, intervals in month_segments(year, self.day):
            segments = []
            for a, b, index in intervals:
                if index not in cache:
                    if index is None:
                        cache[index] = [self.fact("BOUNDARY", "monthly", status="UNKNOWN")]
                    else:
                        pair = label(cycle(month_index(*year_month(index))))
                        cache[index] = self.transit("monthly", pair, self.cases)
                segments.append(dict(start=a, end=b, factIds=cache[index]))
            result.append(dict(month=number, segments=segments))
        return result

    def cycles(self):
        if not self.routes:
            status = "OMITTED" if self.basis == "OMIT" else "UNKNOWN"
            return dict(status=status, routes=[], factIds=[
                self.fact("UNAVAILABLE", "cycle", status=status)])
        # Merge ages only when their possible natal charts are identical.
        groups = defaultdict(list)
        for (month, direction, age), cases in sorted(self.routes.items()):
            groups[month, direction, frozenset(cases)].append(age)
        paths = []
        conditional = len(self.routes) > 1
        multiple_sequences = len({(m, direction) for m, direction, _ in groups}) > 1
        for (month, direction, cases), ages in groups.items():
            base = CYCLE_INDEX[month]
            step = 1 if direction == "FORWARD" else -1
            periods = [self.transit("cycle", label(cycle(base + step * i)), cases, multiple_sequences)
                       for i in range(1, 9)]
            paths.append(dict(monthPillar=month, direction=direction, starts=ages, periods=periods))
        return dict(status="CONDITIONAL" if conditional else "COMMON", routes=paths, factIds=[])

    def build(self):
        counts = Counter(f for case in self.cases for f in self.natal(case))
        self.collect(counts, len(self.cases))
        for key in self.chart["pillars"]:
            if not any(key in dict(case) for case in self.cases):
                self.fact("UNAVAILABLE", key, status="UNKNOWN")
        annual = self.chart["annualLuck"]
        if annual:
            self.transit("annual", label(annual), self.cases)
        else:
            self.fact("UNAVAILABLE", "annual", status="UNKNOWN")
        return dict(facts=self.facts, months=self.months(), cycleAnalysis=self.cycles())
