"""Check the evidence chain, including unsuccessful segmentation controls."""

import unittest

from khitan.core import CAT, read
from tools.jing_check import ADDR, HERE, freeze


class JingCandidate(unittest.TestCase):
    def test_sharing(self):
        a = freeze()
        self.assertEqual(a["tokens"][0][2], list(ADDR[:4]))
        self.assertEqual(a["nearest"], "14.20")
        self.assertEqual(a["images"], 1433)

    def test_recut(self):
        cuts = read(HERE / "recut.tsv")
        self.assertEqual(len(cuts), 24)
        for method in ("gradient", "cnn"):
            subset = [r for r in cuts if r["method"] == method]
            hit = [r for r in subset if r["hits"] == "111111"]
            self.assertEqual(len(hit), 6)
            self.assertEqual(sum(r["nearest"] == "14.20" for r in hit), 2)
            self.assertEqual(sum(r["best_capital_rank"] == "-" for r in subset), 6)
            self.assertTrue(any(float(r["capital_avg"]) < float(r["xi_avg"]) for r in hit))

    def test_sources(self):
        ids = {r["id"] for r in read(CAT / "sources.tsv")}
        w = read(HERE / "witnesses.tsv")
        self.assertEqual(len(w), len({r["id"] for r in w}))
        self.assertFalse(set(r["reference"] for r in w) - ids)
        self.assertEqual([r["address"] for r in w[:6]], list(ADDR))
        urls = read(CAT / "links.tsv")
        self.assertTrue(
            any(
                r["key"] == "sm01" and r["ref"] == "al382" and r["start"] == "1" and r["role"] == "录文"
                for r in urls
            )
        )
        self.assertFalse(
            any(r["ref"] == "al116" and r["key"] == "sm17" and r["role"] == "汉文或合璧" for r in urls)
        )
