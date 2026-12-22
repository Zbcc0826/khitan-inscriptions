"""Compare two long blocks across texts and list all controls for sign alternations."""

from collections import Counter, defaultdict
from itertools import combinations

from .burial import at, normalize
from .core import DATA, LOCAL, read, require, write
from .query import contiguous

BASE = DATA / "studies/season"
OUT = LOCAL / "season"
C = "247-224-254-080-140"
D = "067-366-349-348"
V = ("254", "349", "107", "112")
ALT = ("247-224-349-080-140", "067-366-107-348")


def delta(x, y):
    return [i for i, (a, b) in enumerate(zip(x.split("-"), y.split("-"), strict=True), 1) if a != b]


def walk(rows, context=False):
    five = []
    frames = defaultdict(lambda: defaultdict(list))
    marks = []
    for seq in contiguous(map(normalize, rows), True):
        words = [r["num"] if str(r["ok"]) == "1" else "□" for r in seq]
        for i, word in enumerate(words):
            if word == "□":
                continue
            row = seq[i]
            pos = at(row)

            def near(k):
                return words[i + k] if 0 <= i + k < len(seq) else ""

            parts = word.split("-")
            for j, x in enumerate(parts):
                if len(parts) >= 3 and x in V:
                    key = "-".join(parts[:j] + ["*"] + parts[j + 1 :])
                    frames[key][x].append(pos)
            if (
                word.startswith(("247-224-", "067-366-"))
                or word in ("279-354", "368")
                and near(1) == "279-354"
            ):
                marks.append(
                    dict(
                        at=pos, left2=near(-2), left=near(-1), word=word, right=near(1), right2=near(2)
                    )
                )
            if len(parts) == 5 and near(1).count("-") == 3:
                a, b = delta(word, C), delta(near(1), D)
                five.append(
                    dict(
                        at=pos,
                        second=at(seq[i + 1]),
                        group=row.get("work", row.get("holdout", "")),
                        c=word,
                        d=near(1),
                        dc=len(a),
                        dd=len(b),
                        different=len(a) + len(b),
                        c_pos=",".join(map(str, a)),
                        d_pos=",".join(map(str, b)),
                    )
                )
                if context:
                    five[-1].update(left2=near(-2), left=near(-1), right=near(2), right2=near(3))
    return five, frames, marks


def comparisons(five, frames, marks):
    totals = []
    for flag in ["all", "without_Xiang"]:
        rows = [r for r in five if flag == "all" or r["at"].split()[0] != "Xiang"]
        for k in range(10):
            t = [q for q in rows if q["different"] == k]
            totals.append(
                dict(
                    sample=flag,
                    different=k,
                    n=len(t),
                    denom=len(rows),
                    each_le_one=sum(max(q["dc"], q["dd"]) <= 1 for q in t),
                )
            )
    pairs = []
    profile = Counter()
    for p, q in combinations(five, 2):
        if p["group"] == q["group"]:
            continue
        a, b = delta(p["c"], q["c"]), delta(p["d"], q["d"])
        profile[len(a), len(b)] += 1
        if max(len(a), len(b)) <= 1:
            pairs.append(
                dict(
                    first=p["at"],
                    second=q["at"],
                    dc=len(a),
                    dd=len(b),
                    same_pos=int(bool(a and a == b)),
                )
            )
    hist = [dict(dc=d, dd=e, pairs=profile[d, e]) for d in range(6) for e in range(5)]
    contrast = []
    for key, t in sorted(frames.items()):
        if len(t) < 2:
            continue
        for sign, where in sorted(t.items()):
            contrast.append(
                dict(frame=key, sign=sign, n=len(where), at="|".join(where), variants=len(t))
            )
    cross = []
    for a, b in combinations(V, 2):
        for flag in ["all", "without_Xiang", "without_Xiang_Hu_Gao"]:
            skip = set(flag.split("_")[1:])
            keep = [
                k
                for k, w in frames.items()
                if all(any(p.split()[0] not in skip for p in w.get(x, [])) for x in (a, b))
            ]
            cross.append(
                dict(
                    a=a,
                    b=b,
                    sample=flag,
                    types=len(keep),
                    with_target=int(any(k in ("247-224-*-080-140", "067-366-*-348") for k in keep)),
                )
            )
    return {
        "distances": sorted(five, key=lambda r: (r["different"], r["at"])),
        "totals": totals,
        "pairs": pairs,
        "profile": hist,
        "frames": contrast,
        "robustness": cross,
        "families": marks,
    }


def screen(rows):
    # Compare to the originally queried pair only, preserving differing slots.
    five, _, _ = walk(rows, context=True)
    return [
        dict(
            r,
            reference="UMR"
            if (r["c"], r["d"]) == (C, D)
            else "Xiang"
            if (r["c"], r["d"]) == ALT
            else "near",
        )
        for r in five
        if max(r["dc"], r["dd"]) <= 1
    ]


def run(rows, folder=OUT):
    folder.mkdir(exist_ok=True, parents=True)
    tables = comparisons(*walk(rows))
    for name, records in tables.items():
        file = name + ".tsv"
        require(records, "No rows for " + name)
        write(folder / file, records)
        require(read(folder / file) == read(BASE / file), "Inspect " + file)
    return {name: len(v) for name, v in tables.items()}
