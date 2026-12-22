"""Recount every eligible comparison independently of the image and corpus dependencies."""

import unittest
from collections import Counter
from itertools import combinations

from khitan.core import DATA, index, read


def tab(name):
    return read(DATA / "studies/season" / (name + ".tsv"))


def mismatch(a, b):
    return [i for i, (x, y) in enumerate(zip(a.split("-"), b.split("-")), 1) if x != y]


class Season(unittest.TestCase):
    def test_distances(self):
        rows = tab("distances")
        boxes = index(read(DATA / "studies/fortune/boxes.tsv"), "id")
        self.assertEqual((len(rows), len({r["group"] for r in rows})), (151, 16))
        for r in rows:
            for col, n in [("c", 5), ("d", 4)]:
                self.assertEqual(len(r[col].split("-")), n)
                d = mismatch(r[col], boxes[col.upper()]["signs"])
                self.assertEqual((len(d), ",".join(map(str, d))), (int(r["d" + col]), r[col + "_pos"]))
            self.assertEqual(int(r["different"]), int(r["dc"]) + int(r["dd"]))
        for t in tab("totals"):
            picked = [r for r in rows if t["sample"] == "all" or not r["at"].startswith("Xiang ")]
            self.assertEqual(int(t["denom"]), len(picked))
            have = [r for r in picked if r["different"] == t["different"]]
            self.assertEqual(len(have), int(t["n"]))
            self.assertEqual(
                int(t["each_le_one"]), sum(max(int(r["dc"]), int(r["dd"])) <= 1 for r in have)
            )
        self.assertEqual([int(r["different"]) for r in rows[:5]], [2, 6, 6, 6, 7])
        self.assertEqual(
            (rows[0]["at"], rows[0]["second"], rows[0]["c_pos"], rows[0]["d_pos"]),
            ("Xiang 34.17", "Xiang 34.18", "3", "3"),
        )
        p = Counter()
        tests = set()
        for x, y in combinations(rows, 2):
            if x["group"] == y["group"]:
                continue
            a, b = [mismatch(x[k], y[k]) for k in ("c", "d")]
            p[len(a), len(b)] += 1
            if len(a) <= 1 and len(b) <= 1:
                tests.add((frozenset((x["at"], y["at"])), len(a), len(b), int(bool(a and a == b))))
        self.assertEqual(sum(p.values()), 10294)
        self.assertEqual(
            p,
            Counter(
                {
                    (int(r["dc"]), int(r["dd"])): int(r["pairs"])
                    for r in tab("profile")
                    if int(r["pairs"])
                }
            ),
        )
        self.assertEqual(
            tests,
            {
                (frozenset((r["first"], r["second"])), int(r["dc"]), int(r["dd"]), int(r["same_pos"]))
                for r in tab("pairs")
            },
        )
        self.assertEqual(len(tests), 2)

    def test_frames(self):
        frames = tab("frames")
        self.assertEqual(
            {r["sign"] for r in frames if r["frame"] == "340-262-235-*-020"},
            {"107", "112", "254", "349"},
        )
        for t in tab("robustness"):
            drop = set(t["sample"].split("_")[1:])

            def valid(sign):
                return {
                    r["frame"]
                    for r in frames
                    if r["sign"] == sign and any(a.split()[0] not in drop for a in r["at"].split("|"))
                }

            set1 = valid(t["a"]) & valid(t["b"])
            self.assertEqual(len(set1), int(t["types"]))
        self.assertEqual(
            [int(r["types"]) for r in tab("robustness") if (r["a"], r["b"]) == ("349", "107")],
            [4, 3, 0],
        )

    def test_rankings(self):
        cells = tab("slots")
        for t in tab("focus"):
            sel = [r for r in cells if r["focus"] == "1" and r["id"] == t["id"]]
            self.assertEqual(len(sel), int(t["n"]))
            self.assertEqual(len(set((r["dx"], r["dy"]) for r in sel)), len(sel))
            self.assertEqual(int(t["top5"]), sum(int(r["rank"]) <= 5 for r in sel))
            if not t["pick"]:
                continue
            for r in sel:
                self.assertEqual(
                    r["pick"], min(("254", "349", "107", "112"), key=lambda x: int(r["rank" + x]))
                )
            self.assertEqual(int(t["wins"]), sum(t["sign"] == r["pick"] for r in sel))
        self.assertEqual([r["wins"] for r in tab("focus") if r["id"] in {"X17", "X18"}], ["0", "0"])

    def test_permutations(self):
        for t in tab("permutations"):
            rows = [r for r in tab("neighbors") if r["method"] == t["method"]]
            a = [r for r in rows if r["role"] == "control"]
            b = index(a, "id")
            self.assertEqual(Counter(r["expected"] for r in a), {"254": 2, "349": 5, "107": 3})
            for r in rows:
                self.assertNotEqual(r["neighbor"], r["id"])
                self.assertEqual(r["pick"], b[r["neighbor"]]["expected"])
            hist = Counter()
            for two in combinations(sorted(b), 2):
                for three in combinations(sorted(set(b) - set(two)), 3):
                    lbl = {x: "254" if x in two else "107" if x in three else "349" for x in b}
                    hist[sum(lbl[r["id"]] == lbl[r["neighbor"]] for r in a)] += 1
            n = sum(r["pick"] == r["expected"] for r in a)
            self.assertEqual((sum(hist.values()), n), (2520, int(t["observed"])))
            self.assertEqual(sum(v for k, v in hist.items() if k >= n), int(t["as_good"]))
            self.assertEqual([hist[k] for k in range(11)], [int(t[f"score{k}"]) for k in range(11)])

    def test_review(self):
        survey = tab("survey")
        self.assertEqual(len(survey), 1150 * 26)
        self.assertEqual(sum(int(r["windows"]) for r in survey), 193744)
        rows = tab("columns")
        self.assertEqual(len(rows), 23)
        self.assertEqual(
            (rows[0]["ref"], rows[0]["page"], rows[0]["minimum"]), ("al272", "27", "0.938")
        )
        for r, v in zip(rows, tab("review"), strict=True):
            self.assertEqual(
                [r[k] for k in ["rank", "ref", "page"]], [v[k] for k in ["rank", "ref", "page"]]
            )
            x, y, s, u, w, z = map(
                float, [r[k] for k in ("c_x", "c_y", "c_size", "d_x", "d_y", "d_size")]
            )
            self.assertTrue(
                abs(x - u) <= max(s, z)
                and 1.5 * max(s, z) <= w - y <= 5 * max(s, z)
                and max(s, z) <= 1.6 * min(s, z)
            )
        self.assertEqual(tab("distribution")[0]["total"], "2735")
        self.assertEqual(
            Counter(r["result"] for r in tab("review")),
            {"target": 1, "no": 19, "layout": 2, "control": 1},
        )

    def test_new_witness_and_gaps(self):
        from khitan.season import ALT, C, D, screen

        def examples(c, d):
            return [
                dict(
                    doc="Test",
                    holdout="Sibling",
                    edition=2,
                    scope="excerpt",
                    line=2,
                    slot=k,
                    num=x,
                    ok=1,
                )
                for k, x in enumerate(("368", "279-354", c, d, "006"), 1)
            ]

        for seq, label in [((C, D), "UMR"), (ALT, "Xiang"), ((C, ALT[1]), "near")]:
            rows = examples(*seq)
            (a,) = screen(rows)
            self.assertEqual(
                (a["left2"], a["left"], a["right"], a["group"], a["reference"]),
                ("368", "279-354", "006", "Sibling", label),
            )
            rows[3]["ok"] = 0
            self.assertFalse(screen(rows))
        self.assertFalse(screen(examples("247-224-111-012-140", D)))
        left, right = examples(C, D)[2:4]
        across = dict(right, edition=3, line=3, slot=1)
        self.assertFalse(screen([left, across]))
        self.assertEqual(len(screen([dict(r, scope="full") for r in (left, across)])), 1)
        for r in (dict(right, doc="Other"), dict(right, slot=5)):
            self.assertFalse(screen([left, r]))
