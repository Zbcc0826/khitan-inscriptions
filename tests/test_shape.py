"""Offline checks. These never import torch and do not rerun the image models."""

import unittest
from collections import Counter
from pathlib import Path

from khitan.core import APP, DATA, read
from khitan.database import TABLES
from khitan.sources import permitted, selected

DIR = DATA / "studies" / "shape"


def table(tag):
    return read(DIR / (tag + ".tsv"))


def groups(rows, keys):
    from collections import defaultdict

    d = defaultdict(list)
    for r in rows:
        d[tuple(r[k] for k in keys)].append(r)
    return d


class ShapeTests(unittest.TestCase):
    def test_sources(self):
        inputs = selected("shape")
        self.assertEqual(len(inputs), 25)
        self.assertEqual(len(set(t["name"] for t in inputs)), len(inputs))
        self.assertEqual(sum(int(t["bytes"]) for t in inputs), 97495855)
        for r in inputs:
            permitted(r["url"])
            self.assertEqual(Path(r["name"]).name, r["name"])
            self.assertRegex(r["sha256"], r"^[a-f0-9]{64}$")
        for path in DIR.glob("*.tsv"):
            self.assertEqual(TABLES["shape_" + path.stem], path)
        grid = Counter()
        for r in table("labels"):
            self.assertGreaterEqual(int(r["column"]), 3)
            grid[r["page"]] += sum(c not in (".", "-", "?") for c in r["indices"].split())
        self.assertEqual(grid, {"D": 1060, "X": 776})
        for r in table("historical"):
            self.assertEqual(grid[r["test"]], int(r["positions"]))
            self.assertNotEqual(r["test"], r["train"])
            self.assertLessEqual(int(r["new_correct"]), int(r["new_n"]))

    def test_ranks(self):
        for name, summary, keys in [
            ("single", "single_statistics", ["task", "scene", "mode"]),
            ("hmap", "hmap_statistics", ["task", "scene", "mode"]),
            ("learn", "learn_statistics", ["task", "mode"]),
            ("loans", "loan_statistics", ["scheme", "mode"]),
            ("phrases", "phrase_statistics", ["scene", "method", "length"]),
        ]:
            rows = table(name)
            if name == "phrases":
                for r in rows:
                    r["length"] = str(len(r["K"]))
                    self.assertGreaterEqual(int(r["groups"]), 3)
                    self.assertGreaterEqual(int(r["han_docs"]), 3)
            pool = groups(rows, keys)
            for r in table(summary):
                if r.get("scene") == "no_numerals":
                    continue
                k = tuple(r[x] for x in keys)
                subset = pool.pop(k)
                rr = [float(t["rank"]) for t in subset]
                self.assertEqual(len(rr), int(r["n"]))
                self.assertTrue(all(1 <= x <= len(rr) for x in rr))
                if len(rr) == 1:
                    self.assertEqual(r["mrr"], "")
                else:
                    self.assertEqual(sum(x == 1 for x in rr), int(r["top1"]))
                    self.assertEqual(sum(x <= 5 for x in rr), int(r["top5"]))
                    self.assertAlmostEqual(sum(1 / x for x in rr) / len(rr), float(r["mrr"]), places=5)
                if r.get("open_n"):
                    opened = [float(t["open_rank"]) for t in subset]
                    self.assertTrue(all(1 <= v <= int(r["open_n"]) for v in opened))
                    self.assertEqual(
                        sum(x == 1 for x in opened), int(r.get("open_first", r.get("open_top1")))
                    )
                    self.assertEqual(
                        sum(x <= 5 for x in opened), int(r.get("open_5", r.get("open_top5")))
                    )
            self.assertFalse(pool)

    def test_holdouts(self):
        g = groups(table("learn"), ["task", "mode"])
        ans = {k: set(t["answer"] for t in v) for k, v in g.items()}
        for tag in "SLZHC":
            self.assertEqual(ans[tag, "seen"], ans[tag, "held"])
        targets = set.union(*(ans[k, "held"] for k in "SLZ"))
        self.assertLessEqual(ans["C", "held"], targets)
        self.assertTrue(targets.isdisjoint(ans["H", "held"]))
        self.assertEqual(len(targets) + len(ans["H", "held"]), 98)
        for r in table("learn_statistics"):
            self.assertEqual(int(r["fit"]), int(r["open_n"]) - (98 if r["mode"] == "held" else 0))

    def test_failures_and_substitutions(self):
        m = table("month")
        self.assertEqual(
            sum(t["rank"] == "1" and sorted(t["query"].split()) == sorted("十一月") for t in m), 6
        )
        self.assertEqual([t["rank"] for t in m if t["kind"] == "observed"], ["4"])
        z = read(APP / "zhun" / "zchosen.tsv")
        by = {r["addr"]: r for r in z}
        cnt = Counter(r["old"] for r in z if r["grade"] == "E")
        self.assertEqual(cnt, {r["A"]: int(r["n"]) for r in table("zhunSearch")})
        for r in table("zhun_terms"):
            self.assertIn(r["position"], by)
            if r["status"] != "ok":
                self.assertEqual(r["rank"], "-")
        title = {
            (r["view"], r["method"]): float(r["rank"])
            for r in table("zhun_terms")
            if r["scene"] == "office" and r["position"] == "1.37"
        }
        self.assertEqual(title["print", "whole"], 1)
        self.assertEqual(title["ink", "whole"], 870)
        self.assertEqual(title["ink", "by_position"], 270)
        n = len(set(t["symbol"] for t in z if t["grade"] == "E"))
        for r in table("term_controls"):
            size = int(r["cases"])
            self.assertLessEqual(int(r["first"]), int(r["top5"]))
            self.assertLessEqual(int(r["top5"]), size)
            if r["masked"].startswith("replace"):
                self.assertIn(size, {n, n - 1})
                self.assertLessEqual(int(r["equal_or_better"]), size)
            else:
                self.assertEqual(size, 1)
