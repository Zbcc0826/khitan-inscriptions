"""Compare page-centre proposals against the fixed hand-inspected locations, without torch."""

import math
import sys
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from khitan.core import DATA, read, require

FIXED = DATA / "studies" / "finder"


def evaluate(rows, variant="original"):
    targets = read(FIXED / "anchors.tsv")
    indexed = defaultdict(list)
    for r in rows:
        indexed[r["source"], r["page"], r["label"]].append(r)
    for a in targets:
        key = (a["source"], a["page"], a["label"])
        require(key in indexed, f"Not all 107 pages or labels present: {key}")
        ranks = [
            int(r["rank"])
            for r in indexed[key]
            if math.hypot(float(r["x"]) - float(a["x"]), float(r["y"]) - float(a["y"]))
            <= float(a["radius"])
        ]
        observed = str(min(ranks)) if ranks else "-"
        yield a["id"], a["label"], a[variant], observed


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("ranking", type=Path)
    ap.add_argument("--variant", choices=["original", "all215"], default="original")
    args = ap.parse_args()
    rows = read(args.ranking)
    pages = {(r["id"], r["page"]) for r in read(FIXED / "pages.tsv")}
    for label in ("1", "2", "3"):
        require(
            {(r["source"], r["page"]) for r in rows if r["label"] == label} == pages,
            "Run with --all and include labels 1,2,3",
        )
    results = list(evaluate(rows, args.variant))
    print("window\tlabel\texpected\tobserved")
    for z in results:
        print(*z, sep="\t")
    n = sum(a == b for _, _, a, b in results)
    print(
        f"Exact rank agreement {n}/{len(results)} including expected misses. This is not recognition accuracy."
    )
    if n < len(results):
        raise SystemExit(1)
