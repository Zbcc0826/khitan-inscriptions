"""Check the evidence tables and both search models without images, network or PyTorch."""

import unittest
from collections import Counter
from math import hypot, isfinite

from khitan.core import CAT, index, read, sha
from khitan.gather import DW, HERE, D, K, Q, R, W, audit, classify, contexts, counts, observations
from khitan.sources import permitted, selected
from tools.gather_cv import neighbours, regions, score


def fixture(code, i, doc="X", line=1):
    return dict(doc=doc, line=line, slot=i, edition=line, num=code, work=doc)


class Attendance(unittest.TestCase):
    def test_context(self):
        # Lacunae occupy slots. The deliberately loose context still allows a single unread spacer.
        rows = [
            fixture(K, 1),
            fixture("□", 2),
            fixture(W, 3),
            fixture(R, 4),
            fixture(K, 5),
            fixture(W, 7),
            fixture(R, 8),
            fixture(K, 9),
            fixture(W, 1, "Y"),
            fixture(R, 2, "Y"),
            fixture(K, 3, "Y"),
            fixture(DW, 4, "Y"),
            fixture(R, 5, "Y"),
        ]
        obs = list(observations(rows))
        self.assertEqual([z["left2"] for z in obs if z["role"] == "W"], [K, "", ""])
        self.assertEqual(
            contexts(obs), [dict(left=K, right=R, count=1, groups=1, points="X 1.3", between="□")]
        )
        # Joining is allowed on a continuous change of line in a full transcript, once only.
        seq = [fixture(K, 1), fixture(K, 2), fixture(W, 1, line=2), fixture(R, 2, line=2)]
        self.assertEqual(contexts(observations(seq))[0]["count"], 1)
        seq[2].update(scope="excerpt")
        self.assertEqual(contexts(observations(seq)), [])
        self.assertEqual(classify(dict(form="split", gap=10)), "hit")
        self.assertEqual(classify(dict(form="split", gap=11)), "outside")
        self.assertEqual(classify(dict(form="joint", gap=11)), "hit")
        self.assertEqual(classify(dict(form="compact", gap=5)), "layout")
        with self.assertRaises(ValueError):
            classify(dict(form="split", gap=-1))

    def test_shuffle(self):
        rows = []
        for doc, seq in [
            ("A", [K, D, W, R, "001", W, "002"]),
            ("B", [K, Q, W, R, "003", W, "004", W, "005"]),
        ]:
            rows.extend(fixture(t, j + 1, doc) for j, t in enumerate(seq))
        obs = list(observations(rows))
        self.assertEqual(counts(obs)[0]["conditional_tail"], "1/6")
        self.assertEqual(contexts(obs)[0]["between"], f"{D} | {Q}")
        saved = read(HERE / "observations.tsv")
        summary, parts = counts(saved)
        self.assertEqual(summary["conditional_tail"], "17/1573")
        self.assertEqual([str(r["W"]) for r in parts], [r["W"] for r in read(HERE / "controls.tsv")])
        self.assertEqual(len(contexts(saved)), 140)

    def test_regions(self):
        self.assertEqual(audit()["regions"], 56)
        self.assertEqual(audit()["gaps"], {"unresolved": 1, "miss": 1})
        views = index(read(HERE / "locations.tsv"), "id")
        plan = {(r["ref"], r["page"]) for r in read(HERE / "recheck.tsv")}
        keys = index(regions(), "id")
        self.assertEqual(len(keys), 39)
        for a in keys.values():
            view = views[a["view"]]
            self.assertIn((view["ref"], view["page"]), plan)
            x, y, u, v = map(float, view["rect"].split(","))
            self.assertTrue(x <= float(a["x"]) <= u and y <= float(a["y"]) <= v and float(a["r"]) > 0)
        rows = []
        fixed = read(HERE / "scores.tsv")
        self.assertEqual(len(fixed), 59)
        for s in fixed:
            a = keys[s["id"]]
            self.assertIn(s["label"], a["labels"].split())
            if s["score"]:
                self.assertLessEqual(
                    hypot(float(s["x"]) - float(a["x"]), float(s["y"]) - float(a["y"])), float(a["r"])
                )
                rows.append(
                    (
                        a["ref"],
                        a["page"],
                        int(s["label"]),
                        float(s["score"]),
                        float(s["x"]),
                        float(s["y"]),
                        float(s["size"]),
                    )
                )
        self.assertEqual([str(s["score"]) for s in score(rows)], [s["score"] for s in fixed])

    def test_plan(self):
        sources = index(read(CAT / "sources.tsv"), "id")
        locks = index(selected("gather-scan"), "id")
        self.assertEqual((len(selected("gather")), len(locks)), (23, 41))
        for ref, k in locks.items():
            self.assertEqual((k["sha256"], k["url"]), (sources[ref]["sha256"], sources[ref]["url"]))
            self.assertEqual(k["name"], ref + ".pdf")
            permitted(k["url"])
        for file, n, b in [("pages", 1150, 39), ("recheck", 197, 36)]:
            rows = read(HERE / (file + ".tsv"))
            self.assertEqual(
                (len(rows), len({(r["ref"], r["page"]) for r in rows}), len({r["ref"] for r in rows})),
                (n, n, b),
            )
            for r in rows:
                self.assertIn(r["ref"], locks)
                self.assertTrue(1 <= int(r["page"]) <= int(sources[r["ref"]]["pages"]))
                self.assertTrue(all(220 <= int(t) <= 2048 for t in r["widths"].split(",")))

    def test_review(self):
        views = index(read(HERE / "locations.tsv"), "id")
        for name, n in [("discovery_DW", 17), ("recheck_DW", 23), ("recheck_QW", 3)]:
            review = [s for s in read(HERE / "review.tsv") if s["series"] == name]
            pairs = read(HERE / (name + ".tsv"))
            self.assertEqual((len(review), len(pairs)), (n, n))
            for i, (s, r) in enumerate(zip(review, pairs), 1):
                self.assertEqual(int(s["row"]), i)
                for k in ("ref", "page", "x1", "y1"):
                    self.assertEqual(s[k], r[k])
                if s["view"] != "-":
                    for k in ("ref", "page"):
                        self.assertEqual(views[s["view"]][k], s[k])
        left = ("a", 1, 1, 2.5, 50, 50, 10)
        bad = [
            ("b", 1, 2, 5.0, 50, 70, 10),
            ("a", 2, 2, 3.0, 50, 70, 10),
            ("a", 1, 2, 3.0, 50, 80, 10),
            ("a", 1, 2, 0.9, 50, 70, 10),
        ]
        self.assertFalse(neighbours([left] + bad))
        self.assertEqual(neighbours([left, ("a", 1, 2, 3.0, 50, 70, 10)])[0]["direction"], "v")
        self.assertEqual(neighbours([left, ("a", 1, 2, 3.0, 64, 50, 10)])[0]["direction"], "h")

    def test_numeric(self):
        for prefix, digest in (
            ("discovery_", "c5b4fbc0a210b72e8600a2822be8da0cb042abfb0ee68b2e1de1e53648a94819"),
            ("", "927a1e3e3eabcf94ddba2947bc90401cfd98c2a8340005d28d0bc9669a4173b8"),
        ):
            labels = read(HERE / (prefix + "classes.tsv"))
            self.assertEqual([int(r["label"]) for r in labels], list(range(60)))
            self.assertEqual([r["codes"] for r in labels[1:4]], [D, W, DW])
            self.assertEqual(labels[6]["codes"], "340-127" if prefix else Q)
            path = HERE / (prefix + "weights.tsv")
            self.assertEqual(sha(path), digest)
            c = Counter()
            for line in read(path):
                key = line["key"]
                self.assertEqual(int(line["offset"]), c[key])
                v = line["values"].split()
                self.assertTrue(all(isfinite(float(t)) for t in v))
                c[key] += len(v)
            self.assertEqual(
                (len(c), sum(c.values()), c["7.weight"], c["7.bias"]), (44, 73503, 60 * 64, 60)
            )

    def test_whole_and_parts(self):
        pieces = index(read(HERE / "pieces.tsv"), "id")
        whole = index(read(HERE / "whole.tsv"), "id")
        parts = index(read(HERE / "rankings.tsv"), "id")
        views = index(read(HERE / "locations.tsv"), "id")
        self.assertEqual((len(pieces), len(parts)), (36, 29))
        self.assertEqual(set(pieces), set(whole))
        for key, r in pieces.items():
            v = views[r["view"]]
            self.assertEqual((r["ref"], r["page"]), (v["ref"], v["page"]))
            x, y, u, w = map(float, r["rect"].split(","))
            a, b, c, d = map(float, v["rect"].split(","))
            self.assertTrue(a <= x < u <= c and b <= y < w <= d)
            self.assertEqual(bool(r["split"]), r["code"].count("-") == 1)
            self.assertEqual(key in parts, r["code"].count("-") <= 1)
            h = whole[key]
            self.assertEqual(r["code"], h["query"])
            self.assertEqual(h["rank"] == "", h["seen"] == "0")
            self.assertEqual(int(h["total"]), int(h["H_n"]) * int(h["ext_n"]))
            if key in parts:
                s = parts[key]
                self.assertEqual(s["check"], r["code"])
                self.assertEqual(s["trials"], "27" if r["split"] else "9")
                self.assertTrue(1 <= int(s["rank"]) <= int(s["vocab"]))
                if r["split"]:
                    self.assertTrue(x < float(r["split"]) < u)
        self.assertEqual(whole["QingD"]["where"], whole["HanD"]["where"])
        self.assertEqual(whole["QingC"]["rank"], "1")
        self.assertEqual(parts["QingC"]["beats_alt"], "18")
        self.assertEqual(whole["JueC"]["seen"], "0")
        self.assertEqual(whole["DaoX"]["seen"], "0")
        self.assertEqual(whole["JiaoH"]["H_better"], "240")
        self.assertEqual([whole[r]["ext_rank"] for r in ("DaoX", "MenX", "HanX")], ["1"] * 3)
        self.assertEqual(parts["JiaoH"]["rank"], "314")
        # There are other shapes that strongly prefer H over X, although they match neither.
        self.assertEqual(whole["NanR"]["H_better"], "242")
