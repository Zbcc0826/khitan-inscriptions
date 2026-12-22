"""Word families, literal neighbors, and left endings. No imputed signs."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from khitan.burial import at, normalize
from khitan.core import DATA, LOCAL, read, require, write
from khitan.database import load_layer
from khitan.query import contiguous

BASE = DATA / "studies/fortune"
OUT = LOCAL / "fortune"
A = ("151-081-189", "151-082.1-189", "151-082-189")
B = "335-277"
C = "247-224-254-080"
D = "067-366-349"
E = "020-161-366-151"


def table(rows):
    matches = []
    cases = defaultdict(Counter)
    groups = ["all", "W30", "W33", "D", "C", "C_tail", "A1", "A2", "A3", "AB", "B", "E"]
    for run in contiguous(map(normalize, rows), True):
        words = [z["num"] if str(z["ok"]) == "1" else "□" for z in run]
        for i, t in enumerate(words):
            if t == "□":
                continue

            def near(k):
                return words[i + k] if 0 <= i + k < len(words) else ""

            p, q = near(-1), near(1)
            tags = []
            if t.startswith(D + "-") or t == D:
                tags.append("D")
                if t == D + "-020":
                    tags.append("W30")
                if t == D + "-348":
                    tags.append("W33")
            if t in A:
                tags.append("A" + str(1 + A.index(t)))
                if q == B:
                    tags.append("AB")
            if t == B:
                tags.append("B")
            if t == C:
                tags.append("C")
            if t.startswith(C + "-"):
                tags.append("C_tail")
            if t.startswith(E + "-") or t == E:
                tags.append("E")
            left = p not in ("", "□")
            right = q not in ("", "□")
            for label in ("all", *tags):
                c = cases[label]
                c["tokens"] += 1
                if left:
                    c["with_left"] += 1
                    c["left140"] += p.split("-")[-1] == "140"
                    c["left_multi"] += "-" in p
                    c["left140_multi"] += p.endswith("-140")
                if right:
                    c["with_right"] += 1
                    c["right_B"] += q == B
                    c["right_D"] += q == D or q.startswith(D + "-")
            if tags:
                matches.append(
                    dict(
                        at=at(run[i]),
                        tags=" ".join(tags),
                        left2=near(-2),
                        left=p,
                        word=t,
                        right=q,
                        right2=near(2),
                        origin=run[i]["origin"],
                    )
                )
    totals = [
        dict(
            group=k,
            **{
                key: cases[k][key]
                for key in (
                    "tokens",
                    "with_left",
                    "left140",
                    "left_multi",
                    "left140_multi",
                    "with_right",
                    "right_B",
                    "right_D",
                )
            },
        )
        for k in groups
    ]
    return {"windows": matches, "counts": totals}


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    for k, rows in table(load_layer("extended")).items():
        name = k + ".tsv"
        write(OUT / name, rows)
        if (BASE / name).exists():
            require(read(OUT / name) == read(BASE / name), "Inspect " + name)
        print(name, len(rows))


if __name__ == "__main__":
    main()
