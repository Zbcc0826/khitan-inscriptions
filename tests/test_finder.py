"""Offline checks for the visual experiment and its limits. No neural runtime needed."""

import math
import unittest
from collections import Counter

from khitan.burial import HERE, sensitivity
from khitan.core import CAT, CORPUS, DATA, index, read, sha
from tools.kss_check import evaluate

FIXED = DATA / "studies" / "finder"


class Finder(unittest.TestCase):
    def test_locked_pages(self):
        locks = index(read(CORPUS / "sources.lock.tsv"), "id")
        sources = index(read(CAT / "sources.tsv"), "id")
        plan = read(FIXED / "pages.tsv")
        self.assertEqual(len(plan), 107)
        self.assertEqual(len({(r["id"], r["page"]) for r in plan}), 107)
        self.assertEqual(len({r["id"] for r in plan}), 23)
        for row in plan:
            source = sources[row["id"]]
            self.assertEqual(locks[row["id"]]["sha256"], source["sha256"])
            self.assertTrue(1 <= int(row["page"]) <= int(source["pages"]))
            self.assertTrue(all(220 <= int(t) <= 2048 for t in row["widths"].split(",")))

    def test_weights(self):
        labels = read(FIXED / "classes.tsv")
        self.assertEqual([int(r["label"]) for r in labels], list(range(33)))
        self.assertEqual(labels[3]["codes"], "151-069-311-222")
        file = FIXED / "weights.tsv"
        self.assertEqual(sha(file), "d0d9bda5f60f72ee57a6f81017f018bafcf2d94675671cedafc4b7a12e21c231")
        size = Counter()
        for r in read(file):
            self.assertEqual(int(r["offset"]), size[r["key"]])
            values = r["values"].split()
            self.assertTrue(1 <= len(values) <= 96)
            self.assertTrue(all(math.isfinite(float(x)) for x in values))
            size[r["key"]] += len(values)
        self.assertEqual((len(size), sum(size.values())), (44, 71748))
        self.assertEqual(size["7.weight"], 33 * 64)
        self.assertEqual(size["7.bias"], 33)

    def test_review(self):
        windows = index(read(HERE / "locations.tsv"), "id")
        self.assertEqual(len(windows), 48)
        keys = {(r["id"], r["page"]) for r in read(FIXED / "pages.tsv")}
        anchors = read(FIXED / "anchors.tsv")
        self.assertEqual(len(anchors), 19)
        external = index(read(HERE / "external.tsv"), "item")
        self.assertEqual(len(external), 8)
        for row in anchors:
            target = windows[row["id"]]
            self.assertEqual(
                (target["ref"], target["item"], target["page"]),
                (row["source"], row["item"], row["page"]),
            )
            self.assertIn((row["source"], row["page"]), keys)
            x0, y0, x1, y1 = map(float, target["rect"].split(","))
            self.assertTrue(x0 <= float(row["x"]) <= x1 and y0 <= float(row["y"]) <= y1)
            if row["item"] in external and row["label"] in ("1", "2"):
                field = {"1": "n_rank", "2": "v_rank"}[row["label"]]
                self.assertEqual(external[row["item"]][field], row["original"])
        # Synthetic centres test the matching logic, including the out-of-radius case.
        simulated = [
            dict(r, rank=r["original"], x=r["x"] if r["original"] != "-" else "-999") for r in anchors
        ]
        self.assertTrue(all(expected == seen for _, _, expected, seen in evaluate(simulated)))
        with self.assertRaises(ValueError):
            list(evaluate([]))

    def test_related(self):
        groups = sensitivity(read(HERE / "reference.tsv"))
        self.assertEqual(groups["literal"], dict(groups=4, near=4, near_and_follow=2))
        self.assertEqual(groups["with_T"], groups["literal"])
        self.assertEqual(groups["external"], dict(groups=7, near=5, near_and_follow=4))
