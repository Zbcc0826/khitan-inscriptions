"""Search vertical neighbors. Keep different spellings separate until the last spatial filter."""

import csv
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from khitan.core import read, require, write
from khitan.season import BASE, OUT


def close(a, b):
    s = max(a["size"], b["size"])
    return (
        abs(a["x"] - b["x"]) <= s
        and 1.5 * s <= b["y"] - a["y"] <= 5 * s
        and s <= 1.6 * min(a["size"], b["size"])
    )


def same(a, b):
    return (a["x"] - b["x"]) ** 2 + (a["y"] - b["y"]) ** 2 < max(a["size"], b["size"]) ** 2


def pairs(rows):
    sections = defaultdict(lambda: ([], []))
    for x in rows:
        w = x["word"]
        j = (
            0
            if w.startswith("247-224-") and w.count("-") == 4
            else 1
            if w.startswith("067-366-") and w.count("-") == 3
            else None
        )
        if j is None:
            continue
        a = dict(x)
        for k in ("x", "y", "size", "score"):
            a[k] = float(a[k])
        sections[x["ref"], int(x["page"])][j].append(a)
    ranked = []
    for (ref, page), (c, d) in sorted(sections.items()):
        both = [(a, b) for a in c for b in d if close(a, b)]

        def key(t):
            a, b = t
            return (
                -min(a["score"], b["score"]),
                -a["score"] - b["score"],
                a["word"],
                b["word"],
                a["n"],
                b["n"],
            )

        seen = []
        for a, b in sorted(both, key=key):
            if any(same(a, u) and same(b, v) for u, v in seen):
                continue
            seen.append((a, b))
            ranked.append((key((a, b)), ref, page, a, b))
    for rank, (_, ref, page, a, b) in enumerate(
        sorted(ranked, key=lambda item: (item[0], item[1], item[2])), 1
    ):
        t = dict(rank=rank, ref=ref, page=page, minimum=min(a["score"], b["score"]))
        for prefix, row in (("c", a), ("d", b)):
            for k in ("word", "score", "x", "y", "size"):
                t[prefix + "_" + k] = row[k]
        yield t


def main():
    with (OUT / "field.tsv").open(encoding="utf8", newline="") as f:
        x = list(pairs(csv.DictReader(f, delimiter="\t")))
    for name, t in [
        (
            "columns",
            x[:20]
            + [
                r
                for r in x[20:]
                if (r["ref"], r["page"])
                in {("al272", 17), ("al272", 27), ("al456", 203), ("al456", 381)}
            ],
        ),
        (
            "distribution",
            [
                dict(
                    total=len(x),
                    **{"ge" + str(k): sum(r["minimum"] >= -k for r in x) for k in range(9)},
                )
            ],
        ),
    ]:
        p = name + ".tsv"
        write(OUT / p, t)
        print(name, len(t), "of", len(x))
        if (BASE / p).exists():
            require(read(OUT / p) == read(BASE / p), "Check " + p)


if __name__ == "__main__":
    main()
