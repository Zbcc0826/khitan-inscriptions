"""The new readings remain hypotheses. These tests assert positions and alternative partitions."""

import unittest
from collections import Counter

from khitan import endings
from khitan.core import CAT, index, read
from khitan.ling import HERE, audit, summary, windows
from khitan.sources import permitted, selected


def piece(n, seq, doc="M", line=1, scope="reference"):
    return dict(doc=doc, slot=n, line=line, edition=line, num=seq, scope=scope, holdout=doc)


def modifiers(rows):
    return [x for x in windows(rows) if x["kind"] == "modifier"]


class Ling(unittest.TestCase):
    def test_breaks(self):
        for fields in [["162-362-118-262"], ["162-362", "118-262"], ["162", "362", "118", "262"]]:
            rows = [piece(i, w) for i, w in enumerate(["001", *fields, "162-264", "028-264"], 1)]
            (w,) = modifiers(rows)
            self.assertEqual(w["word"], " ".join(fields))
            self.assertEqual(
                (w["tag"], w["n"], w["left"], w["right"], w["right2"]),
                ("A", len(fields), "001", "162-264", "028-264"),
            )
            self.assertEqual(summary(windows(rows))["modifier_cheng"], 1)
        a, b = piece(3, "162-362"), piece(4, "118-262")
        for pair in [
            [a, piece(5, "118-262")],
            [a, piece(4, "□"), piece(5, "118-262")],
            [a, dict(b, doc="N")],
            [a, piece(1, "118-262", line=2, scope="excerpt")],
            [a, dict(b, num="118-262-140")],
            [piece(2, "162-362-118-262-264")],
        ]:
            self.assertEqual(modifiers(pair), [])
        (w,) = modifiers([a, piece(1, "118-262", line=2)])
        self.assertEqual((w["at"], w["end"]), ("M 1.3", "M 2.1"))
        q = [piece(1, "162-246-262"), piece(2, "162-264")]
        self.assertEqual(summary(windows(q)), {"cheng": 1, "mod_uncertain": 1})

    def test_references(self):
        m = read(HERE / "windows.tsv")
        self.assertEqual(len(m), 61)
        self.assertEqual(Counter(r["n"] for r in m if r["tag"] == "A"), {"1": 4, "2": 4})
        s = audit()
        self.assertEqual(
            [
                s[k]
                for k in "modifier modifier_name modifier_cheng modifier_letters cheng make make_after_epitaph make_then_069 self self_record".split()
            ],
            [11, 1, 1, 4, 15, 5, 3, 3, 12, 2],
        )
        self.assertEqual(
            [r["at"] for r in m if r["kind"] == "modifier" and r["right"] == "162-264"], ["Ling 14.2"]
        )
        self.assertEqual(
            [r["at"] for r in m if r["kind"] == "modifier" and r["right"] == "339-235"], ["Lang 6.4"]
        )
        pairs = index(read(HERE / "pairs.tsv"), "row")
        for k in ("258", "259"):
            self.assertEqual((pairs[k]["right"], pairs[k]["right_form"]), ("339 235", "iir"))
        self.assertEqual(pairs["247"]["right_form"], "mir")

    def test_adjacent(self):
        self.assertEqual(len(set(endings.QUERIES)), 18)
        self.assertFalse(endings.expect("241", ""))
        self.assertEqual(endings.expect("241", "028-289-273"), "097")
        self.assertEqual(endings.expect("068-334", ""), "262")
        self.assertEqual(endings.expect("068-334-341", ""), "")
        seq = [
            "162-362",
            "118-097",
            "241",
            "028-289-273",
            "015-246-262",
            "339-235",
            "162-362-118-097-339",
            "332",
        ]
        z = list(endings.contexts([piece(i, w) for i, w in enumerate(seq, 1)]))
        self.assertEqual([k["agrees"] for k in z], ["yes", "yes"])
        seq[2] = "□"
        z = list(endings.contexts([piece(i, w) for i, w in enumerate(seq, 1)]))
        self.assertEqual(z[0]["expected"], "")
        original = read(HERE / "suffixes.tsv")
        self.assertEqual(len(original), 14)
        records = endings.cross(original)
        self.assertEqual(len(records), 17)
        self.assertEqual(
            [r["at"] for r in records if r["provenance"] == "different"], ["Ling 16.24", "Nan 27.42"]
        )
        views = list(endings.agreement(records))
        self.assertEqual(
            [(q["same_penultimate"], q["same_final"], q["pairs"]) for q in views],
            [(4, 8, 9), (4, 9, 9), (1, 3, 3), (1, 3, 3)],
        )
        rank = read(HERE / "rank.tsv")
        self.assertEqual(len(rank), 22)
        self.assertEqual(sum(q["rank1"] == "1" for q in rank), 17)
        self.assertTrue(all(q["rank2"] == "1" for q in rank))

    def test_frames(self):
        report = endings.reviewed()
        self.assertEqual((report["frames"], report["pages"], report["tests"]), (38, 30, 0))
        self.assertEqual((report["counts"]["variant"], report["counts"]["supplied"]), (1, 2))
        raw = read(HERE / "review.tsv")
        self.assertEqual(sum(1 for r in raw if r["category"] == "mention"), 5)
        self.assertFalse(endings.expect("028-289", ""))
        self.assertFalse(endings.expect("?-334", ""))

    def test_alignment(self):
        rows = read(HERE / "alignment.tsv")
        self.assertEqual(
            Counter(r["change"] for r in rows), {"same": 20, "boundary": 1, "variant": 1, "combined": 1}
        )
        self.assertEqual(len({(a["line"], a["slot"]) for a in rows}), 23)
        mapping = {}
        for a in rows:
            self.assertEqual(int(a["last"]) - int(a["first"]) + 1, len(a["ling"].split()))
            if a["change"] in ("same", "boundary"):
                self.assertEqual(a["proposal"], a["ling"].replace(" ", "-"))
            for x, y in zip(a["font_slots"].split("-"), a["proposal"].split("-"), strict=True):
                self.assertEqual(mapping.setdefault(x, y), y)
        self.assertEqual(len(mapping), 40)
        src = index(read(CAT / "sources.tsv"), "id")
        items = index(read(CAT / "items.tsv"), "id")
        refs = index(read(HERE / "comparisons.tsv"), "key")
        for r in selected("ling"):
            permitted(r["url"])
            self.assertEqual(len(r["sha256"]), 64)
            if r["id"] in src:
                self.assertEqual(r["sha256"], src[r["id"]]["sha256"])
        self.assertEqual(len(refs), 29)
        for x in refs.values():
            self.assertIn(x["item"], items)
            self.assertIn(x["ref"], src)
            self.assertTrue(0 < int(x["pdf"].split("-")[-1]) <= int(src[x["ref"]]["pages"]))
        self.assertEqual({r["dependency"] for r in refs.values() if r["item"] == "sm30"}, {"UYE"})
