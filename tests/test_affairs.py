"""Offline checks of the two boundary readings, contradictory cases and image summaries."""

import unittest
from collections import Counter, defaultdict
from statistics import mean

from khitan import affairs, spacing
from khitan.core import DATA, index, read
from khitan.database import TABLES


def table(name):
    return read(affairs.BASE / (name + ".tsv"))


class Affairs(unittest.TestCase):
    def test_database(self):
        for path in affairs.BASE.glob("*.tsv"):
            self.assertEqual(TABLES["affairs_" + path.stem], path)
        self.assertEqual(len(table("boxes")), 21)
        self.assertEqual(len(table("frames")), 11)

    def test_spacings(self):
        for name, generated in spacing.tables().items():
            self.assertEqual(table(name), [{k: str(v) for k, v in t.items()} for t in generated], name)
        lines = index(table("lines"), "at")
        self.assertEqual([lines[p]["n"] for p in ["19.21", "30.23", "31.13"]], ["2", "4", "2"])
        for row in table("boundaries"):
            f = list(map(float, row["series"].split()))
            self.assertEqual(float(row["score"]), min(f[0], f[-1]) - max(f[1:-1]))
        passed = Counter(
            (r["triplet"], r["a"], r["b"])
            for r in table("repeats")
            if r["both_positive"] == r["three_four"] == "1"
        )
        self.assertEqual(
            {k for k, v in passed.items() if v == 2}, {("E49C E699 E846", "19.21", "30.23")}
        )

    def test_pixels(self):
        boxes = table("blanks")
        self.assertEqual(len(boxes), 270)
        self.assertEqual(Counter(t["best"] for t in boxes[::2]), {"3": 135})
        self.assertEqual(
            Counter(t["best"] for t in boxes[1::2]), {"2": 54, "2 4": 36, "4": 36, "2 5": 9}
        )
        current = {}

        def key(t):
            return tuple(t[i] for i in ["level", "width", "shift", "minimum"])

        for a, b in zip(boxes[::2], boxes[1::2], strict=True):
            self.assertEqual(key(a), key(b))
            current[key(a)] = (a["best"], b["best"])
        held = table("held")
        self.assertEqual(len(held), 32)
        self.assertEqual(len(current), 135)
        self.assertTrue(all(t["line"] not in ("19", "30") for t in table("gaps")))
        for t in held + table("stability"):
            self.assertEqual(current[key(t)], (t["best19"], t["best30"]))
        self.assertEqual({current[key(t)] for t in held}, {("3", "4")})
        self.assertAlmostEqual(
            mean(int(t["test2"]) / (2 * int(t["test_pairs"])) for t in held), 0.774827, places=6
        )
        self.assertEqual(sum(int(r["test2"]) > int(r["test_pairs"]) for r in held), 29)

    def test_boundaries_and_tails(self):
        big, spots = affairs.large()
        self.assertEqual(len(big), 34)
        pairs = index(table("bridge"), "test")
        for tag, locs in spots.items():
            self.assertEqual(" | ".join(locs), pairs[tag]["at"])
        self.assertEqual(pairs["affairs3"]["examples"], "Zhong 25.3")
        self.assertEqual(pairs["affairs4"]["small_n"], "0")
        self.assertEqual(pairs["matters_no_d"]["large_n"], "0")
        tails = defaultdict(set)
        for r in table("tails"):
            tails[r["root"]].add(r["tail"])
            self.assertEqual(len(r["locations"].split(" | ")), int(r["count"]))
        for r in table("sensitivity"):
            if r["mode"] != "drop_work":
                groups = [tails[k] for k in r["roots"].split()]
                self.assertEqual(" ".join(sorted(set.intersection(*groups))), r["shared"])
            else:
                self.assertEqual(r["shared"], "" if r["exclude_or_test"] == "JU" else "244-341")
        self.assertEqual(len(table("preceding")), 18)
        alt = {r["trial"]: int(r["count"]) for r in table("alternatives") if r["rule"] == "pair_end"}
        self.assertEqual([k for k in alt if alt[k]], ["254-341"])
        self.assertEqual(alt["254-341"], 23)

    def test_length_control(self):
        rows = index(table("lengths"), "size")
        all_sizes = rows.pop("all")
        for key in ("total", "all341", "before254", "end341", "end269", "end252"):
            self.assertEqual(sum(int(t[key]) for t in rows.values()), int(all_sizes[key]))
        for n, t in rows.items():
            pairs = t["examples"].split(" | ") if t["examples"] else []
            counter = Counter(p.rsplit(" ", 1)[-1] for p in pairs)
            self.assertEqual(len(pairs), int(t["before254"]))
            self.assertEqual(
                counter, {k: int(v) for k, v in (x.split("=") for x in t["endings"].split())}
            )
            for k in ("341", "269", "252"):
                self.assertEqual(counter[k], int(t["end" + k]))
        self.assertEqual((all_sizes["before254"], all_sizes["end341"]), ("161", "23"))
        self.assertEqual([rows[n]["end341"] for n in "2345"], ["1", "18", "0", "4"])
        four = rows["4"]
        self.assertEqual([four[k] for k in ("total", "all341", "before254")], ["2356", "215", "29"])
        self.assertEqual([four[k] for k in ("end341", "end269", "end252")], ["0", "0", "0"])
        self.assertEqual((four["types"], four["endings"].split()[0]), ("16", "080=17"))

    def test_no_join_across_holes(self):
        def one(slot, num, ok="1", doc="Ref"):
            return dict(doc=doc, line=1, slot=slot, edition=1, num=num, ok=ok, holdout="Ref")

        a = one(1, "262-244")
        b = one(2, "254")
        for rows, yes in [
            ([a, b], True),
            ([a, one(3, "254")], False),
            ([a, one(2, "254", "0")], False),
            ([a, one(2, "254", doc="Other")], False),
        ]:
            window = list(affairs.windows(rows))[0]
            self.assertEqual("split" in window["kind"], yes)
            self.assertEqual(window["group"], "Ref")

    def test_reciprocal_and_separable(self):
        for model, correct, at_least in [("pixel", 7, 8), ("fonts", 8, 2), ("adapted", 9, 1)]:

            def take(k):
                return [t for t in table(k) if t["bank"] == "ink" and t["model"] == model]

            rank = [t for t in take("visual") if t["classes"] == "399"]
            self.assertEqual(len(rank), 9)
            self.assertTrue(all(t["nearest"] == t["desired"] != t["source"] for t in rank))
            q = take("split")
            (a,) = [t for t in q if t["original"] == "1"]
            self.assertEqual((len(q), int(a["hits"])), (36, correct))
            self.assertEqual(sum(float(t["balanced"]) >= float(a["balanced"]) for t in q), at_least)
            (z,) = [t for t in take("neighbors") if t["minimum_larger"] == "7"]
            self.assertEqual((z["pairs"], z["mutual"], z["target"]), ("9144", "1", "1"))

    def test_survey_and_disagreements(self):
        s = table("survey")
        terms = table("terms")
        self.assertEqual((len(s), len(terms)), (23000, 31))
        self.assertEqual(sum(int(r["windows"]) for r in s), 160623)
        self.assertEqual(
            {(r["ref"], r["page"], r["word"]) for r in s},
            {
                (p["ref"], p["page"], w["word"])
                for p in read(DATA / "studies/gather/pages.tsv")
                for w in terms
                if w["top"]
            },
        )
        peak = {(r["word"], r["rank"]): r for r in table("peak")}
        self.assertEqual(len(peak), 184)
        self.assertEqual(len(table("review")), 40)
        cuts = index(table("cuts"), "id")
        for r in table("review"):
            candidate = peak[r["query"], r["rank"]]
            for field in ("ref", "page", "score", "x", "y", "size"):
                self.assertEqual(candidate[field], r[field])
            if r["cut"]:
                self.assertEqual(r["ref"], cuts[r["cut"]]["ref"])
        slots = table("slots")
        self.assertEqual(len(slots), 1500)
        self.assertEqual(
            Counter((r["id"], r["slot"]) for r in slots),
            {
                (t["id"], str(i + 1)): 25
                for t in cuts.values()
                for i, v in enumerate(t["trial"].split("-"))
            },
        )
        for k, n in [("Nu", 5), ("Nu24", 21)]:
            self.assertEqual(
                Counter(r["top"] for r in slots if r["id"] == k and r["slot"] == "4"),
                {"341": n, "269": 25 - n},
            )
        self.assertEqual({r["top"] for r in slots if r["id"] == "R55" and r["slot"] == "1"}, {"172"})

    def test_filter(self):
        p = DATA / "studies/shape"
        z = read(p / "filter.tsv")
        self.assertEqual(len(z), 1085)
        for r in read(p / "filter_counts.tsv"):
            g = [t for t in z if t["task"] == r["task"]]
            selected = [s for s in g if r["method"] == "all" or s[r["method"]] == "1"]
            self.assertEqual((len(g), len(selected)), (int(r["n"]), int(r["kept"])))
            if r["hits"] != "-":
                self.assertEqual(sum(t["match"] == "1" for t in selected), int(r["hits"]))
        for t in z:
            self.assertEqual(t["same"] == "1", t["styles"] == 3 * t["top"])
            if t["strong"] == "1":
                self.assertEqual(t["same"], "1")
                self.assertGreaterEqual(float(t["margin"]), 0.159361)

        def through(tag):
            return {t["number"]: t["top"] for t in z if t["task"] == tag and t["strong"] == "1"}

        self.assertEqual(
            through("pt").items() & through("ink").items(),
            {("287", "打"), ("438", "十"), ("461", "至"), ("1436", "冬"), ("1938", "乙")},
        )
        usage = [
            r
            for r in read(p / "single.tsv")
            if (r["scene"], r["task"], r["mode"]) == ("all", "S", "usage")
        ]
        vocab = {r["answer"] for r in usage}
        a = through("S")
        updated = [a[r["number"]] if a.get(r["number"]) in vocab else r["first"] for r in usage]
        self.assertEqual(sum(x != r["first"] for x, r in zip(updated, usage, strict=True)), 4)
        self.assertEqual(sum(x == r["answer"] for x, r in zip(updated, usage, strict=True)), 7)
