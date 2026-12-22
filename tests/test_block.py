"""Reconstruct ranking statistics without Torch, originals or network access."""

import math
import unittest
from collections import Counter

from khitan.core import DATA, read, sha

BASE = DATA / "studies/block"


def recount(rows, field):
    seen = set()
    out = []
    for rank, r in enumerate(
        sorted(rows, key=lambda r: (-float(r[field]), int(r["pg"]), r["word"], int(r["n"]))), 1
    ):
        if r["target"] and (r["doc"], r["target"]) not in seen:
            seen.add((r["doc"], r["target"]))
            out.append(rank)
    n = len(out)
    return [
        str(e)
        for e in (
            n,
            len(rows),
            n,
            round(sum(i / j for i, j in enumerate(out, 1)) / n, 6) if n else "",
            *(sum(j <= a for j in out) for a in [28, 50, 87]),
            out[-1] if n else "",
        )
    ]


def reported(r):
    return [r[k] for k in "targets windows found ap at28 at50 at87 all_at".split()]


def penalty(x):
    return round(float(x.get("raw", x.get("score"))) - 2 * math.log1p(math.exp(-float(x["logit"]))), 5)


def key(r):
    return r["ref"], int(r["page"]), int(r["n"])


class Surround(unittest.TestCase):
    def test_held(self):
        z = read(BASE / "test.tsv")
        self.assertEqual((len(z), len({r["pg"] for r in z})), (1365, 39))
        self.assertEqual(
            Counter({(r["doc"], r["target"]): r["word"] for r in z if r["target"]}.values()),
            {"026": 14, "262": 14},
        )
        for t in z:
            self.assertEqual(penalty(t), float(t["new"]))
        scores = read(BASE / "scores.tsv")
        self.assertEqual(len(scores), 18)
        for r in scores:
            pool = [t for t in z if r["group"] in ("all", t["doc"], t["word"])]
            self.assertEqual(recount(pool, "new" if r["variant"] == "adjusted" else "raw"), reported(r))
        for r, t in zip(read(BASE / "lateral.tsv"), z, strict=True):
            for name in "doc pg word n".split():
                self.assertEqual(t[name], r[name])
            t["ink"] = float(r["ink"])
        for r in read(BASE / "sides.tsv"):
            for t in z:
                t["side"] = round(
                    float(t["raw" if r["appearance"] == "score" else "new"])
                    - int(r["penalty"]) * t["ink"],
                    5,
                )
            self.assertEqual(recount(z, "side"), reported(r))

    def test_development(self):
        d = read(BASE / "dev.tsv")
        self.assertEqual(len(d), 27)
        b = max(
            d, key=lambda r: (float(r["ap"]), -int(r["all_at"]), -int(r["steps"]), -float(r["weight"]))
        )
        self.assertEqual([b["steps"], b["weight"], b["all_at"]], ["400", "2", "9"])
        self.assertEqual(
            sha(BASE / "weights.tsv"),
            "5e1abfd7ee532b29eec2cd7c91b1a62418d21c0724ffca7d139ad71ff111e651",
        )
        offsets = Counter()
        for r in read(BASE / "weights.tsv"):
            self.assertEqual(offsets[r["key"]], int(r["offset"]))
            v = list(map(float, r["values"].split()))
            self.assertTrue(v and all(map(math.isfinite, v)))
            offsets[r["key"]] += len(v)
        self.assertEqual(len(offsets), 26)

    def test_field(self):
        rows = read(BASE / "field.tsv")
        self.assertEqual(len(rows), 8050)
        valid = {(r["ref"], int(r["page"])) for r in read(DATA / "studies/gather/pages.tsv")}
        self.assertEqual({key(t) for t in rows}, {(*q, n) for q in valid for n in range(1, 8)})
        for rank, t in enumerate(sorted(rows, key=lambda r: (-float(r["score"]), *key(r))), 1):
            self.assertEqual(rank, int(t["before"]))
            self.assertEqual(penalty(t), float(t["combined"]))
            self.assertEqual(bool(t["ink"]), float(t["score"]) >= 0.60)
        self.assertEqual(
            rows,
            sorted(rows, key=lambda t: (-float(t["combined"]), int(t["page"]), int(t["n"]), t["ref"])),
        )
        for i, t in enumerate(rows, 1):
            self.assertEqual(i, int(t["after"]))
        for r, t in zip(read(BASE / "first.tsv"), rows[:100], strict=True):
            self.assertEqual(key(r), key(t))
        for kind in ("score", "combined"):
            f = kind + "_side"
            scored = [
                dict(r, value=round(float(r[kind]) - 12 * float(r["ink"]), 5)) for r in rows if r["ink"]
            ]
            self.assertEqual(len(scored), 1414)
            ranked = sorted(scored, key=lambda r: (-r["value"], *key(r)))[:40]
            self.assertGreater(ranked[-1]["value"], 0.6)
            calc = [r for r in read(BASE / "ink.tsv") if r["rule"] == f]
            for i, (t, r) in enumerate(zip(ranked, calc, strict=True), 1):
                self.assertEqual((key(t), t["value"], i), (key(r), float(r[f]), int(r["position"])))
            if kind == "combined":
                self.assertEqual(
                    [key(t) for t in ranked], [key(t) for t in read(BASE / "readings.tsv")[:40]]
                )
        notes = read(BASE / "readings.tsv")
        self.assertEqual(len(notes), 43)
        self.assertEqual(len({r["location"] for r in notes[:8] if r["kind"] == "indexed"}), 6)
        for t in notes:
            self.assertEqual(key(t), key(rows[int(t["after"]) - 1]))
