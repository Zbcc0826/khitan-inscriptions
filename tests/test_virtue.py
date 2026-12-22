"""Recount the plan, duplicates, and control cases from plain release tables."""

import unittest
from collections import Counter, defaultdict

from khitan.core import DATA, read


def tab(name):
    return read(DATA / "studies/virtue" / (name + ".tsv"))


W = "019-224-327"


class Virtue(unittest.TestCase):
    def test_concordance(self):
        rows = tab("windows")
        self.assertEqual(len(rows), 188)
        four = [r for r in rows if r["word"] == "368"]
        self.assertEqual(len(four), 60)
        self.assertEqual(
            [(r["at"], r["right"]) for r in four if r["right"].startswith("247-019-")],
            [("Xuan 14.9", "247-019-045")],
        )
        hits = {r["at"]: r["left"] for r in rows if r["word"] == W}
        self.assertEqual(
            hits,
            {
                "Xuan 21.7": "066-080",
                "Xuan 29.16": "340-244-112-261",
                "Zhong 43.45": "190",
                "Dao 37.6": "190",
            },
        )
        self.assertEqual(set(hits), {r["at"] for r in tab("review") if r["class"] == "indexed"})

    def test_survey(self):
        nwindows = Counter()
        self.assertEqual(len({r["word"] for r in tab("terms")}), 39)
        for r in tab("survey"):
            nwindows[r["word"]] += int(r["windows"])
        self.assertEqual(nwindows, {W: 8029, W + "-131": 8027})
        peaks = tab("peak")
        found = {(r["word"], r["rank"]) for r in peaks}
        self.assertEqual(len(found), 11)
        self.assertTrue(all(float(r["score"]) > 0 for r in peaks))
        reviews = tab("review")
        self.assertEqual(found, {(r["word"], r["rank"]) for r in reviews})
        short = [r for r in reviews if r["word"] == W and r["class"] != "longer"]
        self.assertEqual(len({r["group"] for r in short}), 7)
        self.assertEqual(
            Counter(r["class"] for r in short), {"indexed": 4, "external": 3, "variant": 2}
        )

    def test_plan_coverage_and_controls(self):
        pairs = tab("pairs")
        m = defaultdict(list)
        for r in pairs:
            m[r["ref"], int(r["page"]), r["family"]].append(r)
        for pg in range(2, 8):
            for kind in ("number", "after", "last"):
                rows = m["al302", pg, kind]
                self.assertEqual([int(r["rank"]) for r in rows], list(range(1, 25)))
        self.assertEqual(sum(r["ref"] == "al302" for r in pairs), 432)
        for (ref, pg, kind), expected in [
            (("al116", 547, "number"), ("368", "247-019-104")),
            (("al428", 17, "number"), ("368", "247-019-152")),
            (("al428", 17, "after"), ("247-019-152", "119")),
            (("al116", 533, "last"), ("190", W)),
            (("al116", 620, "last"), ("190", W)),
        ]:
            r = m[ref, pg, kind][0]
            self.assertEqual((r["left"], r["right"]), expected)

    def test_chinese(self):
        rows = [r for r in tab("chinese") if r["term"] == "四德" and not r["control"]]
        self.assertEqual(len(rows), 4)
        self.assertEqual({r["following"] for r in rows}, {"兼備", "偕備", "名高", "之維"})
        self.assertEqual({r["family"] for r in rows if r["following"].endswith("備")}, {"Geng"})
        counts = {r["term"]: int(r["hits"]) for r in tab("counts") if r["excluded"] == "0"}
        self.assertEqual(
            [counts[x] for x in ("五德兼備", "四德", "惻", "悼惻", "哀惻")], [1, 5, 4, 0, 0]
        )
