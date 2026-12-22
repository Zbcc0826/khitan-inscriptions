"""Offline reference and boundary checks. The small examples below are synthetic."""

import unittest
from collections import Counter

from khitan.burial import HERE, A, B, M, N, P, T, classify, masked, summary
from khitan.core import CAT, CORPUS, index, read


def make(seq, doc="T", line=1, scope="reference"):
    return [
        dict(doc=doc, line=line, slot=i, edition=line, scope=scope, num=z, ok=int("□" not in z))
        for i, z in enumerate(seq, 1)
    ]


class Burial(unittest.TestCase):
    def test_literal_ending_and_gaps(self):
        c = list(classify(make([N[0], B, "□", M[1], "171-051-123", "186-149-051-122"])))
        self.assertEqual(len(c), 1)
        self.assertEqual(
            (c[0]["kind"], c[0]["offset"], c[0]["close_offset"], c[0]["missing_near"]), ("NV", 2, 4, 0)
        )
        self.assertEqual(list(classify(make([N[0], B, "001", "□", M[0]])))[0]["missing_near"], 1)
        self.assertEqual(list(classify(make([N[0], B, M[0]])))[0]["mountain"], "")
        for tail in ([M[0]], ["001"] * 4 + [M[1]]):
            self.assertFalse(list(classify(make([N[0], A, *tail])))[0]["mountain"])
        for off, expected in ((22, True), (23, False)):
            x = [N[0], B, "001", M[0]] + ["001"] * (off - 3) + ["186-149-051"]
            self.assertEqual(bool(list(classify(make(x)))[0]["close"]), expected)

    def test_not_joined(self):
        c = list(classify(make([N[0], "□", A, "001", M[0]])))
        self.assertEqual([r["kind"] for r in c], ["N_only", "V_only"])
        for example in [
            make([N[0]]) + make([B, "001", M[0]], doc="Q", line=2),
            make([N[0]]) + make([B, "001", M[0]], line=3),
            make([N[0]], scope="excerpt") + make([B, "001", M[0]], scope="excerpt", line=2),
            make([N[0]]) + make(["001", "002", B])[2:],
        ]:
            self.assertNotIn("NV", [r["kind"] for r in classify(example)])
        pair = make([N[0]]) + make([B, "001", M[0]], line=2)
        self.assertEqual(list(classify(pair))[0]["kind"], "NV")

    def test_separate_initials_and_permutations(self):
        _, result = summary(make([N[0], B, P, M[0], N[1], A, "001", M[0], N[0], T, "001", M[1]]))
        self.assertEqual(result["only_082"]["NV"]["near"], 1)
        self.assertEqual(result["literal"]["NV"]["near"], 2)
        self.assertEqual(result["with_T"]["NV"]["near"], 3)
        self.assertEqual(result["bp"], ["T 1.2"])
        self.assertEqual(masked(make([P, "151-□-311-222"]))["151-?-311-?"]["tokens"], 1)

    def test_external_addresses(self):
        items = index(read(CAT / "items.tsv"), "id")
        sources = index(read(CAT / "sources.tsv"), "id")
        locks = index(read(CORPUS / "sources.lock.tsv"), "id")
        known = {r["key"] for r in read(CORPUS / "documents.tsv")}
        windows = index(read(HERE / "locations.tsv"), "id")
        for r in windows.values():
            self.assertIn(r["item"], items)
            self.assertEqual(locks[r["ref"]]["sha256"], sources[r["ref"]]["sha256"])
            self.assertTrue(1 <= int(r["page"]) <= int(sources[r["ref"]]["pages"]))
            x, y, a, b = map(int, r["rect"].split(","))
            self.assertTrue(0 <= x < a and 0 <= y < b)
        tests = index(read(HERE / "external.tsv"), "item")
        self.assertFalse(known.intersection(tests))
        self.assertTrue(set(tests) <= set(r["item"] for r in windows.values()))
        self.assertEqual(
            Counter(r["follow"] for r in tests.values()), {"yes": 5, "no": 2, "unknown": 1}
        )
        self.assertEqual(sum(r["near"] in M and 2 <= int(r["offset"]) <= 4 for r in tests.values()), 6)
        self.assertEqual(len(read(HERE / "reference.tsv")), 25)
