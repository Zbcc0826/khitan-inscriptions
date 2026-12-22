"""Audit per-block scores offline, search locations, and whole-page ranks."""

import math
import sys
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from khitan.core import DATA, LOCAL, read, require, sha, write

BASE = DATA / "studies/tiles"
OUT = LOCAL / "tiles"


def audit():
    rows = read(BASE / "hold.tsv")
    seen = set()
    for r in rows:
        j = (r["doc"], r["line"], r["slot"])
        require(j not in seen and j[0] in ("Ling", "Xu", "Gu"), j)
        seen.add(j)
        v = list(map(int, r["ranks"].split(",")))
        require(
            1 <= len(v) == int(r["length"]) == len(r["seen"]) <= 7 and 1 <= min(v) <= max(v) <= 470, j
        )
        require(
            set(r["seen"] + r["word_seen"] + r["auto_ok"]) <= set("01") and 1 <= int(r["guess"]) <= 7, j
        )
        require(r["word_seen"] == "0" or "0" not in r["seen"], j)
        require(int(r["auto_ok"]) == int(r["length"] == r["guess"] and max(v) == 1), j)
    require(len(seen) == 3187, "Unexpected count")
    observed = {}
    for doc in ("Gu", "Ling", "Xu", "all"):
        for k in ("all", "seen", "new", "unseen_sign"):
            parts = [
                r
                for r in rows
                if (doc == "all" or r["doc"] == doc)
                and (
                    k == "all"
                    or k == "seen"
                    and r["word_seen"] == "1"
                    or k == "new"
                    and r["word_seen"] == "0"
                    or k == "unseen_sign"
                    and "0" in r["seen"]
                )
            ]
            ranks = [
                int(t)
                for r in parts
                for a, t in zip(r["seen"], r["ranks"].split(","))
                if a == "0" or k != "unseen_sign"
            ]
            observed[doc, k] = (
                len(parts),
                sum(r["guess"] == r["length"] for r in parts),
                sum(set(r["ranks"].split(",")) == {"1"} for r in parts),
                sum(int(r["auto_ok"]) for r in parts),
                len(ranks),
                ranks.count(1),
                sum(n <= 5 for n in ranks),
            )
    scores = read(BASE / "hold_scores.tsv")
    require(len(observed) == len(scores), "Incomplete summary")
    for s in scores:
        j = (s["doc"], s["slice"])
        require(
            observed.pop(j)
            == tuple(int(s[k]) for k in "words length_ok known_ok auto_ok signs top top5".split()),
            j,
        )
    return len(seen)


def lookup(rows):
    plots = defaultdict(list)
    for r in rows:
        plots[r["ref"], r["page"], r["word"]].append(
            (int(r["n"]), float(r["x"]), float(r["y"]), float(r["score"]))
        )
    return plots


def compare(rows):
    plots = lookup(rows)
    for a in read(BASE / "anchors.tsv"):
        k = (a["ref"], a["page"], a["word"])
        require(k in plots, "Missing location set " + str(k))
        n = min(
            (
                i
                for i, x, y, _ in plots[k]
                if math.hypot(x - float(a["x"]), y - float(a["y"])) <= float(a["radius"])
            ),
            default="-",
        )
        require(str(n) == a["rank"], f"{k}: expected {a['rank']}, obtained {n}")
        yield n


def page_scores(rows, labels):
    """Every exact group in the three held-out texts, not selected successes."""
    plots = lookup(r for r in rows if r["ref"] == "al116")
    terms = {k[2] for k in plots}
    require(len(terms) == 43, "Need the 43 queries")
    checks = []
    for r in labels:
        w = r["reference"]
        if w not in terms:
            continue
        pg, x1, y1, x2, y2 = map(int, r["box"].split(","))

        def inside(x, y):
            return abs(x - (x1 + x2) / 2) <= 0.30 * (x2 - x1) and abs(y - (y1 + y2) / 2) <= 0.30 * (
                y2 - y1
            )

        near = [(i, s) for i, x, y, s in plots["al116", str(pg), w] if inside(x, y)]
        rank, score = min(near, default=("-", "-"))
        other = sorted(v for v in terms if v != w and len(v.split("-")) == len(w.split("-")))
        false = [
            min((i for i, x, y, _ in plots["al116", str(pg), u] if inside(x, y)), default=8)
            for u in other
        ]
        checks.append(
            dict(
                doc=r["doc"],
                line=r["edition"],
                slot=r["slot"],
                page=pg,
                length=len(w.split("-")),
                rank=rank,
                score=score,
                controls=len(other),
                ctrl1=false.count(1),
                ctrl7=sum(t <= 7 for t in false),
            )
        )
    require(len(checks) == 137, "Check the query set, page coverage and source edition.")
    return checks


def candidates(rows, labels):
    """Treat a partial-word hit as a miss. Only the 39 measured pages count."""
    truth = defaultdict(list)
    for r in labels:
        pg, x, y, xx, yy = map(int, r["box"].split(","))
        truth[str(pg), r["reference"]].append((x, y, xx, yy))
    pages = {k[0] for k in truth}
    seen = {}
    ready = []
    scan = [r for r in rows if r["ref"] == "al116" and r["page"] in pages]
    require(len({r["page"] for r in scan}) == 39, "Expected 39 pages")
    for r in sorted(scan, key=lambda r: (int(r["page"]), r["word"], int(r["n"]))):
        pg, w, n = r["page"], r["word"], int(r["n"])
        x, y, s = float(r["x"]), float(r["y"]), float(r["score"])
        match = None
        for j, (a, b, c, d) in enumerate(truth[pg, w]):
            if abs(x - (a + c) / 2) <= 0.30 * (c - a) and abs(y - (b + d) / 2) <= 0.30 * (d - b):
                match = (pg, w, j)
                break
        hit = match is not None and match not in seen
        if hit:
            seen[match] = s
        ready.append((n, s, hit, bool(truth[pg, w]), len(w.split("-"))))
    terms = {r["word"] for r in scan}
    for z in (0, 1, 2, 3):
        gold = sum(
            len(positions)
            for (_, w), positions in truth.items()
            if w in terms and (not z or min(3, len(w.split("-"))) == z)
        )
        selected = [t for t in ready if not z or min(3, t[-1]) == z]
        for cut in ("all", "0", "1", "1.5", "2"):
            for n in (1, 7):
                result = [t for t in selected if t[0] <= n and (cut == "all" or t[1] >= float(cut))]
                yield dict(
                    length=z,
                    minimum=cut,
                    limit=n,
                    targets=gold,
                    windows=len(result),
                    matched=sum(t[2] for t in result),
                    no_label=sum(not t[3] for t in result),
                )


def show(checks):
    for z in [0, 1, 2, 3]:
        group = [r for r in checks if not z or min(3, int(r["length"])) == z]
        v = [str(r["rank"]) for r in group]
        print(
            "length",
            ["all", "one", "two", "3+"][z],
            "targets",
            len(group),
            "at 1/3/7:",
            *[sum(i != "-" and int(i) <= cut for i in v) for cut in (1, 3, 7)],
            "control 1/7/total:",
            *[sum(int(t[a]) for t in group) for a in ("ctrl1", "ctrl7", "controls")],
        )


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--scan", choices=["samples", "held", "full"])
    args = cli.parse_args()
    print(audit(), "verified block records")
    show(read(BASE / "search.tsv"))
    if not args.scan:
        return
    table = read(OUT / (args.scan + ".tsv"))
    if args.scan != "held":
        print(len(list(compare(table))), "verified ranks including misses and alternate queries")
    if args.scan != "samples":
        results = page_scores(table, read(OUT / "hold_words.tsv"))
        write(OUT / "search.tsv", results)
        write(OUT / "cuts.tsv", list(candidates(table, read(OUT / "hold_words.tsv"))))
        require(sha(OUT / "cuts.tsv") == sha(BASE / "cuts.tsv"), "Window counts differ")
        require(
            sha(OUT / "search.tsv") == sha(BASE / "search.tsv"), "Whole-page ranks or scores differ"
        )


if __name__ == "__main__":
    main()
