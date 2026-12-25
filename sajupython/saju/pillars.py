from datetime import date

STEMS = "갑을병정무기경신임계"
BRANCHES = "자축인묘진사오미신유술해"
MAIN = "계기갑을무병정기경신무임"
ELEMENTS = ("wood", "fire", "earth", "metal", "water")
GODS = (("비견", "겁재"), ("식신", "상관"), ("편재", "정재"),
        ("편관", "정관"), ("편인", "정인"))


def pair(stem, branch):
    return {"stem": STEMS[stem % 10], "branch": BRANCHES[branch % 12]}


def cycle(index):
    return pair(index, index)


def day_index(day):
    # 2026-12-01 = 己酉, zero-based index 45.
    return ((day - date(2026, 12, 1)).days + 45) % 60


def month_index(year, month):
    # month 0 is the Tiger month, 11 is the Ox month.
    return (12 * (year - 4) + 2 + month) % 60


def hour_pair(day, hour):
    branch = ((hour + 1) // 2) % 12
    return pair(day * 2 + branch, branch)


def god(day, stem):
    other = STEMS.index(stem)
    return GODS[(other // 2 - day % 10 // 2) % 5][(day - other) % 2]


def analyze(pillars, day):
    counts = dict.fromkeys(ELEMENTS, 0)
    relations = {}
    for key, pillar in pillars.items():
        if pillar is None:
            relations[key] = None
            continue
        stem = pillar["stem"]
        main = MAIN[BRANCHES.index(pillar["branch"])]
        for item in (stem, main):
            counts[ELEMENTS[STEMS.index(item) // 2]] += 1
        relations[key] = {"stem": "일원" if key == "day" else god(day, stem),
                          "branch": god(day, main)}
    counts["total"] = sum(counts.values())
    return counts, relations
