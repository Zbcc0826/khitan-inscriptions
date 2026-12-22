"""Cross-check the printed sources, rubbing, repeated blocks and counterexamples offline."""

import unittest
from collections import Counter
from itertools import combinations

from khitan.core import DATA, index, read


def table(name):
    return read(DATA / "studies/fortune" / (name + ".tsv"))


class Fortune(unittest.TestCase):
    def test_survey(self):
        terms = table("terms")
        survey = table("survey")
        pages = read(DATA / "studies/gather/pages.tsv")
        self.assertEqual((len(terms), len(survey), len(pages)), (44, 14950, 1150))
        self.assertEqual(
            {(r["ref"], r["page"], r["word"]) for r in survey},
            {(p["ref"], p["page"], r["word"]) for r in terms if r["top"] for p in pages},
        )
        self.assertEqual(sum(int(r["windows"]) for r in survey), 100524)
        self.assertTrue(all(0 <= int(r["windows"]) <= 7 for r in survey))
        self.assertEqual(
            Counter(r["word"] for r in table("peak")),
            {r["word"]: int(r["top"]) for r in terms if r["top"]},
        )

    def test_sequence(self):
        counts = index(table("counts"), "group")
        windows = table("windows")
        boxes = index(table("boxes"), "id")
        for k in counts:
            if k == "all":
                continue
            self.assertEqual(int(counts[k]["tokens"]), sum(k in r["tags"].split() for r in windows))
        self.assertEqual(
            [
                int(counts["all"][k])
                for k in ("tokens", "with_left", "left140", "left_multi", "left140_multi")
            ],
            [19977, 18939, 1022, 15263, 1016],
        )
        self.assertEqual({r["at"] for r in windows if "AB" in r["tags"]}, {"Zhong 38.33", "Hu 32.1"})
        self.assertEqual(boxes["W31"]["signs"], boxes["W30"]["signs"])
        self.assertEqual(boxes["W33"]["signs"], boxes["D"]["signs"])
        self.assertEqual(boxes["C2"]["signs"], boxes["C"]["signs"])
        self.assertEqual(
            {r["at"]: r["right"] for r in windows if r["word"] == boxes["C"]["signs"]},
            {"Xu 17.19": "□"},
        )
        self.assertEqual([r["at"] for r in windows if r["word"] == boxes["D"]["signs"]], ["Xiang 18.2"])
        self.assertEqual(
            [
                r["at"]
                for r in windows
                if r["word"] == boxes["W30"]["signs"] and r["left"].endswith("-140")
            ],
            ["Dao 19.33"],
        )

    def test_images(self):
        boxes = index(table("boxes"), "id")
        data = table("stone")
        expected = {
            (k, lay, i): s
            for k, r in boxes.items()
            for i, s in enumerate(r["signs"].split("-"), 1)
            for lay in ("print", "rubbing")
        }
        self.assertEqual({(r["id"], r["layer"], int(r["slot"])): r["expected"] for r in data}, expected)
        ids = ("W30", "W31", "D", "W33")
        preds = {
            (r["layer"], r["id"]): int(r["rank020"]) < int(r["rank348"])
            for r in data
            if r["id"] in ids and r["slot"] == "4"
        }
        self.assertEqual([preds["print", k] for k in ids], [True, True, False, False])
        self.assertEqual([preds["rubbing", k] for k in ids], [True, True, False, True])
        m = table("matches")
        self.assertEqual({(r["a"], r["b"]) for r in m}, set(combinations(ids, 2)))
        shift = table("shift")
        self.assertEqual(len(shift), 25)
        origin = next(r for r in shift if float(r["dx"]) == float(r["dy"]) == 0)
        for ix, key in enumerate(("same", "cross", "other"), 1):
            self.assertAlmostEqual(
                float(origin[key]), sum(float(r["corr"]) for r in m if int(r["pairing"]) == ix)
            )
        for r in shift:
            self.assertEqual(
                int(r["hit"]), sum((int(r[k]) > 0) == (boxes[k]["signs"].endswith("020")) for k in ids)
            )
            self.assertEqual(
                int(r["wins"]), float(r["same"]) > max(float(r["cross"]), float(r["other"]))
            )
        self.assertEqual(
            [sum(int(r["hit"]) == 4 for r in shift), sum(int(r["wins"]) for r in shift)], [10, 18]
        )
