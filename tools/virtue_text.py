"""Tabulate every number + 德 in the fixed Chinese texts and all relevant spellings in extended."""

import re
import sys
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from khitan.burial import at, normalize
from khitan.core import DATA, LOCAL, SOURCES, read, require, sha, write
from khitan.database import load_layer
from khitan.query import contiguous

BASE = DATA / "studies/virtue"
OUT = LOCAL / "virtue"
W = "019-224-327"
CHAIN = "247-019-"
SIGNS = ("029", "030", "368")


def windows(rows):
    for run in contiguous(map(normalize, rows), True):
        s = [r["num"] if str(r["ok"]) == "1" else "□" for r in run]
        for i, q in enumerate(s):
            if (
                q not in ("119", "190", *SIGNS)
                and not q.startswith(CHAIN)
                and not q.endswith("-224-327")
            ):
                continue

            def near(j):
                return s[i + j] if 0 <= i + j < len(s) else ""

            yield dict(
                at=at(run[i]),
                left2=near(-2),
                left=near(-1),
                word=q,
                right=near(1),
                right2=near(2),
                origin=run[i]["origin"],
            )


def chinese():
    for r in read(DATA / "studies/shape/inputs.tsv"):
        if r["group"] == "text" or r["name"] == "stc.txt":
            require(sha(SOURCES / r["name"]) == r["sha256"], r["name"])
    sys.path.insert(0, str(ROOT / "tools/shape"))
    from hanlex import corpus

    texts = corpus()
    require(len(texts) == 793, "Check the Chinese snapshots")
    entries = []
    counts = Counter()
    for vol, piece, title, group, parts in texts:
        # Match inside one uninterrupted span only. Keep the Han family tree visible.
        for pos, phrase in enumerate(parts, 1):
            for h in [
                "四德",
                "五德",
                "兼備",
                "偕備",
                "哀惻",
                "悼惻",
                "惻",
                "四德兼備",
                "四德偕備",
                "五德兼備",
            ]:
                counts[group == "excluded", h] += phrase.count(h)
            for m in re.finditer("[一二三四五六七八九十兩]德", phrase):
                key = (vol, piece)
                entries.append(
                    dict(
                        vol=vol,
                        piece=piece,
                        title=title,
                        genre=group,
                        span=pos,
                        char=m.start() + 1,
                        term=m[0],
                        following=phrase[m.end() : m.end() + 2],
                        family="Geng" if key in {(5, 46), (6, 30)} else "",
                        control="pedigree" if key == (5, 19) else "",
                    )
                )
    stats = [
        dict(excluded=int(ex), works=sum((r[3] == "excluded") == ex for r in texts), term=w, hits=n)
        for (ex, w), n in sorted(counts.items())
    ]
    return entries, stats


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument(
        "--han",
        action="store_true",
        help="Also recount all thirteen Chinese volumes with the shape inputs.",
    )
    options = p.parse_args()
    OUT.mkdir(exist_ok=True, parents=True)
    tables = {"windows": list(windows(load_layer("extended")))}
    if options.han:
        tables["chinese"], tables["counts"] = chinese()
    for k, rows in tables.items():
        file = k + ".tsv"
        write(OUT / file, rows)
        if (BASE / file).exists():
            require(read(OUT / file) == read(BASE / file), "Differences in " + file)
        print(file, len(rows))


if __name__ == "__main__":
    main()
