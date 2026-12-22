"""No network. No private files. Run even on a fresh clone."""

import json
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from khitan.core import APP, ROOT, from_num, number, read
from khitan.database import build, connect
from khitan.ingest import install, parse
from khitan.query import catalog, concordance, corpus, evidence, frequency, item
from khitan.rebuild import apply
from khitan.sources import checked, permitted, selected
from khitan.studies import screen
from khitan.verify import verify


class PublicData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.db = Path(cls.temp.name) / "test.sqlite"
        cls.counts = build(cls.db, custom=ROOT / "examples")

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_metadata(self):
        meta = verify()
        self.assertEqual(
            (meta["items"], meta["sources"], meta["links"], meta["images"]), (221, 636, 1073, 249)
        )
        self.assertEqual(self.counts["cells"], 1433 + 11 + 5)

    def test_published_anchors(self):
        with closing(connect(self.db)) as con:
            self.assertEqual(catalog(con, "萧仲恭")[0]["id"], "sm23")
            self.assertEqual(len(catalog(con, script="大字")), 88)
            self.assertTrue(item(con, "lo12")["images"])
            self.assertEqual(evidence(con, "Gao", 15, 15)["changes"][0]["after"], "162-174-189-289")
            self.assertEqual(evidence(con, "Zhun", 15, 1)["zchosen"][0]["addr"], "15.0+")
            self.assertEqual(evidence(con, "Dao", 30, 32)["changes"][0]["after"], "262")

    def test_no_example_leakage(self):
        with closing(connect(self.db)) as con:
            with self.assertRaises(ValueError):
                corpus(con, "small")
            with self.assertRaises(ValueError):
                screen(con)
            demo = screen(con, "example")
            self.assertEqual(demo["eligible_new_groups"], [])
            self.assertEqual(len(demo["hits"]["280 262 119"]), 1)
            self.assertEqual(len(corpus(con, "large")), 1433)
            self.assertEqual(len(corpus(con, "large", "combined")), 1433)
            self.assertEqual(len(corpus(con, "large", "example")), 5)

    def test_whole_blocks_and_barriers(self):
        with closing(connect(self.db)) as con:
            r = corpus(con, "small", "example")
            self.assertEqual(len(concordance(r, "small", "U+18C8C")), 2)
            self.assertEqual(len(concordance(r, "small", "𘮘 𘱆 𘲌")), 1)
            self.assertEqual(len(concordance(r, "small", "?-108-254 311-151-290")), 1)
            self.assertEqual(concordance(r, "small", "254"), [])
            self.assertEqual(concordance(r, "small", "311-151-290 026", True), [])
            self.assertTrue(all("□" not in z["form"] for z in frequency(r, 2)))
            self.assertEqual(sum(z["n"] for z in frequency(r, 2)), 5)
            # Only consecutive edition lines may be joined within one complete text.
            test = [dict(t, scope="reference") for t in r]
            self.assertEqual(len(concordance(test, "small", "311-151-290 026", True)), 1)
            test[6]["edition"] = 7
            self.assertEqual(concordance(test, "small", "311-151-290 026", True), [])
            self.assertEqual(concordance(test[:1] + test[2:], "small", "280 119", True), [])

    def test_large_is_separate(self):
        with closing(connect(self.db)) as con:
            rows = corpus(con, "large")
            self.assertEqual(len(concordance(rows, "large", "A976")), 3)
            self.assertEqual(len(concordance(rows, "large", "□")), 3)
            self.assertEqual(sum(z["n"] for z in frequency(rows)), 1320)
            with self.assertRaises(ValueError):
                concordance(rows, "large", "119")
            with self.assertRaises(ValueError):
                from_num("A976")

    def test_mappings(self):
        self.assertEqual(number("𘲌"), "119")
        self.assertEqual(number("𘯡𘯢"), "174-175")
        self.assertEqual(from_num("215"), from_num("x460"))
        self.assertEqual(number(from_num("□-108-254")), "□-108-254")

    def test_patch_guards(self):
        first = read(APP / "changes.tsv")[0]
        key = ("Gao", 15, 15)
        before = {key: from_num(first["before"])}
        after = apply(before, [first])
        self.assertNotEqual(before, after)
        self.assertEqual(number(after[key]), first["after"])
        with self.assertRaises(ValueError):
            apply(after, [first])

    def test_locked_source_guard(self):
        groups = selected("small") + selected("large") + selected("evidence")
        groups += selected("burial")
        groups += selected("finder")
        groups += selected("nu")
        self.assertEqual(len(groups), 42)
        for entry in groups:
            permitted(entry["url"])
        for url in (
            "http://real.mtak.hu/a",
            "https://localhost/a",
            "file:///tmp/x",
            "https://raw.githubusercontent.com@localhost/file",
        ):
            with self.assertRaises(ValueError):
                permitted(url)
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "v5.json").write_text("{}", encoding="utf8")
            with self.assertRaises(ValueError):
                checked(groups[0], folder)

    def test_no_overwrite_or_partial_import(self):
        with tempfile.TemporaryDirectory() as folder:
            src = ROOT / "examples/small.json"
            path = Path(folder) / "private"
            self.assertFalse(install(src, path, True)["saved"])
            self.assertFalse(path.exists())
            self.assertTrue(install(src, path)["saved"])
            with self.assertRaises(ValueError):
                install(src, path)
            self.assertEqual(len(list(path.iterdir())), 1)

    def test_input_errors(self):
        obj = json.loads((ROOT / "examples/small.json").read_text(encoding="utf8"))
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / "candidate.json"
            for update in (
                {"id": "../outside"},
                {"rights": ""},
                {"item": "lm21"},
                {"lines": []},
                {"item": "sm23", "group": "false_independent"},
                {"lines": [{"line": 1, "blocks": ["1"]}]},
                {"lines": obj["lines"][::-1]},
                {"lines": [{"line": 1, "blocks": ["U+18C8C"]}]},
                {"id": "Gao"},
                {"url": "file:///tmp/path"},
                {"weird": True},
            ):
                candidate = {**obj, **update}
                f.write_text(json.dumps(candidate), encoding="utf8")
                with self.assertRaises(ValueError):
                    install(f, Path(folder) / "extras", True)
            f.write_text('{"id":"a","id":"b"}', encoding="utf8")
            with self.assertRaises(ValueError):
                parse(f)


if __name__ == "__main__":
    unittest.main()
