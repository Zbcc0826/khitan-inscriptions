"""The contextual test also runs on the published windows without private sources."""

import unittest
from collections import Counter

from khitan.burial import A, B
from khitan.core import CORPUS, DATA, index, read
from khitan.nu import HERE, summaries, survey


class NuStudy(unittest.TestCase):
    def test_eligible_positions(self):
        rows = read(HERE / "frames.tsv")
        self.assertEqual(
            Counter(r["kind"] for r in rows), dict(title=95, M=35, direction=26, A=14, M2=8, B=4, T=1)
        )
        s = summaries(rows)
        self.assertEqual(s["B"]["after_title"], 2)
        self.assertEqual(s["B"]["after_N"], 2)
        self.assertEqual(
            s["B"]["thresholds"],
            dict(zip(("10", "15", "20", "22", "23", "30", "40"), (2, 3, 4, 4, 4, 4, 4))),
        )
        self.assertEqual(s["A"]["reaches40"], 14)
        self.assertEqual(s["A"]["close22"], 1)
        self.assertEqual(s["A"]["thresholds"]["23"], 2)
        self.assertEqual(s["north_south"], {"001": 12, "364": 1})
        self.assertEqual(index(rows, "at")["Gu 15.19"]["close40"], "23")
        self.assertEqual(index(rows, "at")["KL 20.24"]["close"], "15")
        self.assertFalse(any(r["kind"] == "B" and r["left_class"] == "M" for r in rows))

    def test_no_interpolation(self):
        def row(i, s, doc="mock"):
            return dict(line=1, edition=1, slot=i, num=s, doc=doc)

        t = list(
            survey(
                [
                    row(1, "133-018"),
                    row(2, B),
                    row(3, "□"),
                    row(4, "006-140"),
                    row(6, "186-149-051"),
                    row(7, A),
                    row(8, "186-149-051", "else"),
                ]
            )
        )
        self.assertEqual(t[1]["left_class"], "M")
        self.assertEqual(t[1]["next_mountain"], "2")
        self.assertEqual(t[1]["unclear4"], 1)
        self.assertEqual((t[1]["n40"], t[1]["close40"], t[2]["n40"]), (2, "", 0))

    def test_comparisons(self):
        src = index(read(CORPUS / "sources.lock.tsv"), "id")
        wins = index(read(HERE / "windows.tsv"), "id")
        self.assertEqual(len(wins), 33)
        for w in wins.values():
            self.assertIn(w["ref"], src)
            x, y, u, v = map(float, w["rect"].split(","))
            self.assertTrue(0 <= x < u and 0 <= y < v)
        cols = index(read(HERE / "within.tsv"), "id")
        self.assertEqual(set(cols), {k for k, r in wins.items() if r["role"] != "row"})
        for k, c in cols.items():
            self.assertEqual(wins[k]["compare"], c["compare"])
            self.assertEqual(c["tries"], "625")
            self.assertTrue(0 <= int(c["wins"]) <= 625)
        self.assertEqual(
            [cols[k]["wins"] for k in ("Nu1", "H3", "H20", "H47")], ["454", "536", "0", "621"]
        )
        self.assertEqual(cols["HuA"]["rank"], cols["JueB"]["rank"])
        font = index(read(HERE / "font_scores.tsv"), "id")
        self.assertEqual(set(font), set(index(read(HERE / "halves.tsv"), "id")))
        self.assertEqual((font["Nu4"]["rank_M"], font["Nu1"]["rank_M"]), ("3", "67"))
        locations = index(read(DATA / "studies/burial/locations.tsv"), "id")
        for r in locations.values():
            self.assertIn(r["ref"], src)
        self.assertEqual(locations["NuWuGu"]["item"], "sm10")
        self.assertEqual(locations["KlNext"]["page"], "222")
