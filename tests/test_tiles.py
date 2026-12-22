"""A complete offline recount, including false alarms and rank ties."""

import math
import unittest
from collections import Counter

from khitan.core import DATA, read, sha
from tools.tiles_check import BASE, audit, compare


class Tiles(unittest.TestCase):
    def test_blocks(self):
        self.assertEqual(audit(), 3187)
        rows = read(BASE / "hold.tsv")
        self.assertEqual(sum(int(r["auto_ok"]) for r in rows), 2682)
        self.assertEqual(sum(r["seen"].count("0") for r in rows), 32)

    def test_blind_search(self):
        checks = read(BASE / "search.tsv")
        self.assertEqual(len(checks), 137)
        self.assertEqual(
            [sum(r["rank"] != "-" and int(r["rank"]) <= j for r in checks) for j in (1, 3, 7)],
            [117, 133, 136],
        )
        self.assertEqual(
            [sum(int(r[k]) for r in checks) for k in ("ctrl1", "ctrl7", "controls")], [19, 93, 2214]
        )
        self.assertEqual(
            [(r["doc"], r["line"], r["slot"]) for r in checks if r["rank"] == "-"], [("Xu", "1", "12")]
        )
        counts = read(BASE / "cuts.tsv")
        self.assertEqual(len(counts), 40)
        for row in counts:
            n = int(row["length"])
            pool = [r for r in checks if n == 0 or min(3, int(r["length"])) == n]
            ok = sum(
                r["rank"] != "-"
                and int(r["rank"]) <= int(row["limit"])
                and (row["minimum"] == "all" or float(r["score"]) >= float(row["minimum"]))
                for r in pool
            )
            self.assertEqual((len(pool), ok), (int(row["targets"]), int(row["matched"])))
            self.assertLessEqual(ok + int(row["no_label"]), int(row["windows"]))

    def test_coordinate_check(self):
        locs = read(BASE / "anchors.tsv")
        pages = {(r["ref"], r["page"]) for r in read(BASE / "samples.tsv")}
        self.assertEqual(len(pages), 10)
        self.assertEqual(pages, {(r["ref"], r["page"]) for r in locs})
        valid = {(r["ref"], r["page"]) for r in read(DATA / "studies/gather/pages.tsv")}
        self.assertTrue(pages <= valid)
        synthetic = [
            dict(
                r, n=1 if r["rank"] == "-" else r["rank"], x=0 if r["rank"] == "-" else r["x"], score=0
            )
            for r in locs
        ]
        self.assertEqual(Counter(compare(synthetic)), {1: 23, 3: 2, 4: 1, "-": 1})
        synthetic[0]["x"] = 0
        with self.assertRaises(ValueError):
            list(compare(synthetic))

    def test_weights(self):
        size = Counter()
        for i, h in enumerate(
            (
                "886479e5461eca5354df500574a079f229c3793fb987398548821359314a8beb",
                "d8275e4f354dcfe15808a9b27ac88ff8fff9bbe32586856b056101aead57ccd6",
            ),
            1,
        ):
            p = BASE / f"weights{i}.tsv"
            self.assertEqual(sha(p), h)
            for r in read(p):
                k = r["key"]
                self.assertEqual(int(r["offset"]), size[k])
                v = r["values"].split()
                self.assertTrue(0 < len(v) <= 96 and all(math.isfinite(float(t)) for t in v))
                size[k] += len(v)
        self.assertEqual(
            (len(size), sum(size.values()), size["6.bias"], size["6.weight"]),
            (38, 214565, 471, 471 * 120),
        )
