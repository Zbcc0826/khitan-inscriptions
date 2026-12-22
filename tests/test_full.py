"""Run locally after rebuild. Never request data from a test."""

import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from khitan.core import LOCAL
from khitan.database import build, connect, load_layer
from khitan.query import concordance, corpus
from khitan.studies import run


@unittest.skipUnless((LOCAL / "layers/extended.tsv").is_file(), "optional local snapshots")
class FullData(unittest.TestCase):
    def test_frozen_studies(self):
        summary = run("all")
        self.assertEqual(summary["119"]["shared"][0]["one"], "Zhong 34.6")
        self.assertEqual(summary["119"]["conditional_if_all"], "1/120")
        self.assertEqual(summary["343"]["layers"]["full"]["complete"], 9)
        self.assertEqual(summary["children"]["proposals"][0]["types"], "131-108-254")
        self.assertEqual(summary["pair"]["changes"], 154)
        self.assertEqual(summary["nu"]["B"]["close22"], 4)
        self.assertEqual(summary["nu"]["A_without_N"]["close22"], 0)
        g = summary["gather"]
        self.assertEqual(g["possible"], [("142-341", "373")])
        self.assertEqual(g["overlap"], dict(W=80, K=4, R=4, both=3))
        self.assertEqual(g["repeated"][0]["between"], "162-067 | 026-244-334 | ∅")
        self.assertEqual(g["reduced"]["conditional_tail"], "12/143")
        self.assertEqual(g["outside_text"]["hit"], 2)
        self.assertEqual(len(g["skip"]), 5)
        b = summary["burial"]
        self.assertEqual(b["literal"]["NV"]["total"], 5)
        self.assertEqual(b["literal"]["N_only"]["total"], 6)
        self.assertEqual(b["literal"]["V_only"]["total"], 13)
        self.assertEqual(b["with_T"]["NV"]["near_and_close"], 4)
        self.assertEqual(b["mask"]["151-?-311-?"]["unique"], "151-069-311-222")

    def test_known_counts_and_line_control(self):
        with TemporaryDirectory() as folder:
            db = Path(folder) / "corpus.sqlite"
            stats = build(db, "extended")
            self.assertEqual(stats["cells"], 21234 + 1433)
            with closing(connect(db)) as con:
                rows = corpus(con, "small")
                self.assertEqual(len(concordance(rows, "small", "280 262 119")), 1)
                self.assertEqual(len(concordance(rows, "small", "280 262 119", True)), 2)
                self.assertEqual(len(concordance(rows, "small", "026 262 119", True)), 1)
                hit = concordance(rows, "small", "119")
                self.assertEqual(len(hit), 6)
                self.assertEqual(next(i for i in hit if i["doc"] == "Xuan")["edition_line"], 27)
                self.assertEqual(len(concordance(rows, "small", "□-108-254 311-151-290")), 1)
                self.assertEqual(len(concordance(rows, "small", "?-108-254 311-151-290")), 3)

    def test_ambiguous_and_excluded(self):
        rows = load_layer("extended")
        by = {(r["doc"], r["line"], r["slot"]): r for r in rows}
        self.assertEqual(by["Ye", "9", "29"]["num"], "□-108-254")
        self.assertEqual(by["Xu", "62", "12"]["ok"], "0")
        self.assertEqual(by["Dao", "30", "32"]["num"], "262")
        self.assertFalse(any(r["doc"] == "HU" for r in rows))
        self.assertNotIn(("Xuan", "2", "1"), by)
        self.assertEqual(len({r["work"] for r in rows}), 21)


if __name__ == "__main__":
    unittest.main()
