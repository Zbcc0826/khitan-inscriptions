"""Replicate the distinction between shape, variant reading and grammatical function."""

import unittest
from collections import Counter, defaultdict

from khitan.affairs import BASE
from khitan.core import DATA, index, read

ER = {"269", "341"}


def totals(t):
    return int(t["top341"]) + int(t["top269"])


class TestEr(unittest.TestCase):
    def test_held(self):
        rows = read(BASE / "er_hold.tsv")
        old = read(DATA / "studies/tiles/hold.tsv")
        keys = {f"{t['doc']} {t['line']}.{t['slot']}": t for t in old}
        self.assertEqual(set(index(rows, "at")), set(keys))
        self.assertEqual(len(rows), 3187)
        for r in rows:
            self.assertEqual(r["length"], keys[r["at"]]["length"])
            self.assertEqual(r["first5"].split()[0], r["top"])
            self.assertEqual(
                sum(int(v) for k, v in r.items() if k.startswith("top") and k != "top")
                + int(r["other"]),
                25,
            )
            self.assertEqual(int(r["shifts"]), 25)
        for n, yes, no in [
            (None, (148, 145, 136), (3039, 4, 3)),
            ("4", (25, 23, 22), (272, 0, 0)),
        ]:
            for positive, wanted in [(True, yes), (False, no)]:
                q = [
                    r
                    for r in rows
                    if (r["reference"] in ER) == positive and (not n or r["length"] == n)
                ]
                self.assertEqual(
                    (len(q), sum(t["top"] in ER for t in q), sum(totals(t) == 25 for t in q)),
                    wanted,
                )
        self.assertEqual(
            {t["at"] for t in rows if t["reference"] not in ER and totals(t) == 25},
            {"Xu 50.1", "Gu 3.10", "Gu 18.6"},
        )
        self.assertEqual(
            [(t["at"], t["reference"], t["top269"]) for t in rows if t["top269"] != "0"],
            [("Xu 47.12", "269", "25")],
        )
        self.assertEqual(Counter(t["reference"] for t in rows)["341"], 147)

    def test_nu(self):
        rows = index(read(BASE / "er_nu.tsv"), "id")
        slots = read(BASE / "slots.tsv")
        for k in ("Nu", "Nu24"):
            votes = Counter(r["top"] for r in slots if r["id"] == k and r["slot"] == "4")
            self.assertEqual(totals(rows[k]), 25)
            for code in ER:
                self.assertEqual(int(rows[k]["top" + code]), votes[code])
        self.assertEqual([totals(rows[k]) for k in ("ill", "die", "age")], [20, 7, 25])
        self.assertEqual(rows["die"]["top252"], "18")

    def test_other_groups(self):
        pairs = read(BASE / "er_pairs.tsv")
        self.assertEqual(len(pairs), 50)
        self.assertEqual(set(Counter(t["at"] for t in pairs).values()), {5})
        for r in pairs:
            loc = r["examples"].split(" | ") if r["examples"] else []
            self.assertEqual(len(loc), int(r["elsewhere"]))
            self.assertLessEqual(len(loc), int(r["total"]))
        both = [t for t in pairs if t["original"].endswith("-269") and t["substitute"] == "341"]
        self.assertEqual({t["at"]: t["elsewhere"] for t in both}, {"Xu 47.12": "55", "KL 14.10": "8"})
        tails = defaultdict(dict)
        for r in read(BASE / "er_tails.tsv"):
            if r["mode"] == "held":
                tails[r["head"]][r["tail"]] = int(r["count"])
        self.assertEqual(set(tails["021"]) & set(tails["244"]), {"140", "254", "327", "341", "347"})
        self.assertEqual([tails[x]["341"] for x in ("021", "244")], [52, 7])
