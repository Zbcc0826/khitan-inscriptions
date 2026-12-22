"""Compile a queryable SQLite database from the text files. All source files remain read-only."""

import sqlite3
from contextlib import closing
from pathlib import Path

from .core import (
    APP,
    CAT,
    CORPUS,
    DATA,
    DB,
    LOCAL,
    atomic,
    index,
    legible,
    metrics,
    number,
    read,
    require,
)
from .ingest import additions

# Constant table names; do not turn user JSON keys into SQL identifiers.
TABLES = {
    x: CAT / (x + ".tsv") for x in ("items", "sources", "links", "images", "relations", "missing")
}
TABLES.update(
    {
        x: APP / (x + ".tsv")
        for x in (
            "changes",
            "printed_positions",
            "pair_audit",
            "chronology_notes",
            "wu_disagreements",
            "gao9",
            "open_positions",
            "reading_disputes",
            "zhun_candidates",
            "zhun_counts",
        )
    }
)
TABLES.update(
    {
        x: CORPUS / (x + ".tsv")
        for x in ("documents", "codepoints", "snapshots", "ye_positions", "wu_positions")
    }
)
TABLES.update({x: APP / "zhun" / (x + ".tsv") for x in ("zchosen", "zfinal", "zglyph", "zrefs")})
TABLES["evidence119"] = DATA / "studies" / "119" / "head262.tsv"
TABLES["doubles"] = DATA / "studies" / "343" / "full_four.tsv"


for study, tables in (
    (
        "affairs",
        (
            "large",
            "bridge",
            "windows",
            "tails",
            "sensitivity",
            "terms",
            "survey",
            "peak",
            "review",
            "boxes",
            "lines",
            "visual",
            "split",
            "neighbors",
            "gaps",
            "calibration",
            "segments",
            "boundaries",
            "repeats",
            "blanks",
            "stability",
            "held",
            "cuts",
            "slots",
            "preceding",
            "alternatives",
            "lengths",
            "er_hold",
            "er_nu",
            "er_pairs",
            "er_tails",
            "frames",
        ),
    ),
    ("burial", ("reference", "locations", "external", "related")),
    (
        "gather",
        (
            "inputs",
            "external",
            "locations",
            "predictions",
            "observations",
            "frames",
            "controls",
            "anchors",
            "scores",
            "classes",
            "discovery_classes",
            "pages",
            "recheck",
            "discovery_DW",
            "recheck_DW",
            "recheck_QW",
            "extra",
            "review",
            "pieces",
            "rankings",
            "whole",
        ),
    ),
    (
        "ling",
        (
            "windows",
            "pairs",
            "alignment",
            "inputs",
            "comparisons",
            "endings",
            "rank",
            "suffixes",
            "witnesses",
            "agreement",
            "frames",
            "review",
        ),
    ),
    ("finder", ("classes", "pages", "anchors")),
    ("tiles", ("hold", "hold_scores", "anchors", "samples", "search", "cuts")),
    ("block", ("dev", "test", "scores", "first", "field", "lateral", "sides", "ink", "readings")),
    ("fortune", ("boxes", "counts", "matches", "peak", "shift", "stone", "survey", "terms", "windows")),
    (
        "season",
        (
            "boxes",
            "columns",
            "distances",
            "distribution",
            "families",
            "focus",
            "frames",
            "neighbors",
            "pairs",
            "peak",
            "permutations",
            "profile",
            "review",
            "robustness",
            "slots",
            "survey",
            "terms",
            "totals",
        ),
    ),
    ("virtue", ("windows", "chinese", "counts", "pairs", "terms", "survey", "peak", "review")),
    ("jing", ("witnesses", "recut", "signctrl", "signtest")),
    (
        "shape",
        (
            "inputs",
            "labels",
            "historical",
            "single",
            "single_statistics",
            "pairs",
            "hmap",
            "hmap_statistics",
            "phrase_statistics",
            "phrases",
            "month",
            "zhunSearch",
            "zhun_terms",
            "zhun_scout",
            "term_controls",
            "loans",
            "loan_statistics",
            "filter",
            "filter_counts",
            "learn",
            "learn_statistics",
        ),
    ),
    ("nu", ("windows", "halves", "within", "font_scores", "frames")),
):
    TABLES.update({study + "_" + x: DATA / "studies" / study / (x + ".tsv") for x in tables})


def load_layer(name, folder=LOCAL / "layers"):
    expected = index(read(CORPUS / "snapshots.tsv"), "layer")
    require(name in expected, f"unknown layer: {name}")
    path = Path(folder) / (name + ".tsv")
    require(path.is_file(), "Missing small-script layer. Run python -m khitan rebuild first.")
    rows = read(path)
    for k, val in metrics(rows).items():
        require(str(val) == expected[name][k], f"snapshot mismatch {name}: {k}")
    documents = index(read(CORPUS / "documents.tsv"), "doc")
    for r in rows:
        require(
            r["num"] == number(r["token"])
            and r["work"] == documents[r["doc"]]["holdout"]
            and r["ok"] == str(int(legible(r["token"]))),
            "edited content in a frozen snapshot",
        )
    return rows


def quote(s):
    return '"' + s.replace('"', '""') + '"'


def copy_table(con, name, rows):
    cols = [quote(field) for field in rows[0]]
    con.execute(f"CREATE TABLE {quote(name)} (" + ", ".join(k + " TEXT" for k in cols) + ")")
    stmt = f"INSERT INTO {quote(name)} VALUES (" + ", ".join("?" for _ in cols) + ")"
    con.executemany(stmt, (tuple(r.values()) for r in rows))


def cell(row):
    return tuple(
        row[k] for k in ("doc", "line", "slot", "edition", "num", "token", "ok", "origin", "status")
    ) + (row.get("locator", row.get("box", "")),)


def build(path=DB, layer=None, custom=None, layer_dir=LOCAL / "layers"):
    """No source text or local data in a public build unless requested."""
    with atomic(path) as tmp, closing(sqlite3.connect(tmp)) as con:
        con.execute("PRAGMA foreign_keys=ON")
        for name, source in TABLES.items():
            copy_table(con, name, read(source))
        con.executescript("""
        CREATE UNIQUE INDEX item_id ON items(id);
        CREATE UNIQUE INDEX source_id ON sources(id);
        CREATE UNIQUE INDEX image_id ON images(image);
        CREATE INDEX linked_item ON links(key);
        CREATE INDEX linked_source ON links(ref);
        CREATE UNIQUE INDEX edit_key ON changes(doc,line,slot);
        CREATE UNIQUE INDEX evidence_position ON printed_positions(doc,line,slot);
        CREATE TABLE metadata (name TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE units (
          doc TEXT PRIMARY KEY, script TEXT, title TEXT, item TEXT REFERENCES items(id),
          holdout TEXT, scope TEXT, edition TEXT, source TEXT, url TEXT, rights TEXT,
          contributor TEXT, notes TEXT, tooling TEXT
        );
        CREATE TABLE cells (
          doc TEXT NOT NULL REFERENCES units(doc), line INTEGER, slot INTEGER,
          edition INTEGER, num TEXT, token TEXT, ok INTEGER NOT NULL, origin TEXT,
          status TEXT, locator TEXT, PRIMARY KEY(doc,line,slot),
          CHECK (slot > 0 AND line > 0 AND ok IN(0,1))
        );
        CREATE INDEX cell_code ON cells(num);
        CREATE VIEW bibliography AS SELECT l.key AS item, s.id AS source_id,
          l.role, s.author, s.year, s.title, l.pdf AS pages, l.note, s.url
          FROM links l JOIN sources s ON l.ref=s.id;
        CREATE VIEW corpus AS SELECT u.script, u.title, u.holdout, u.scope, u.item, c.*
          FROM cells c JOIN units u ON c.doc=u.doc;
        """)
        con.execute("INSERT INTO metadata VALUES ('small_layer', ?)", (layer or "none",))
        con.execute("""INSERT INTO units VALUES
          ('Zhun','large','耶律凖墓志','lm21','Zhun','reference','2017 / proposed alignment',
          'WuZhun','','see NOTICE.md','','A indices are shape matches, not readings','')""")
        # A numbers are tentative glyph matches. Leave three editorial insertions unread.
        for r in read(APP / "zhun" / "zchosen.tsv"):
            code = "A" + r["old"] if r["grade"] != "?" else "□"
            con.execute(
                "INSERT INTO cells VALUES (?,?,?,?,?,?,?,?,?,?)",
                (
                    "Zhun",
                    r["line"],
                    r["pos"],
                    r["line"],
                    code,
                    "",
                    int(r["grade"] == "E"),
                    "WuZhun",
                    r["grade"],
                    r["addr"],
                ),
            )
        if layer:
            rows = load_layer(layer, layer_dir)
            for d in read(CORPUS / "documents.tsv"):
                con.execute(
                    "INSERT INTO units VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        d["doc"],
                        "small",
                        d["title"],
                        d["key"],
                        d["holdout"],
                        "reference",
                        layer,
                        d["source_id"],
                        "",
                        "source specific",
                        "",
                        "",
                        "",
                    ),
                )
            con.executemany("INSERT INTO cells VALUES (?,?,?,?,?,?,?,?,?,?)", map(cell, rows))
        if custom is not None:
            for record, rows in additions(custom):
                con.execute(
                    "INSERT INTO units VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        record["id"],
                        record["script"],
                        record["title"],
                        record.get("item"),
                        record["group"],
                        record["scope"],
                        record["edition"],
                        record["source"],
                        record.get("url", ""),
                        record["rights"],
                        record["contributor"],
                        record.get("notes", ""),
                        record.get("tooling", ""),
                    ),
                )
                con.executemany("INSERT INTO cells VALUES (?,?,?,?,?,?,?,?,?,?)", map(cell, rows))
        require(not con.execute("PRAGMA foreign_key_check").fetchall(), "broken foreign key")
        con.commit()
        require(con.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "bad SQLite")
        counts = {
            name: con.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
            for name in ("items", "sources", "links", "images", "changes", "units", "cells")
        }
    return dict(layer=layer or "none", **counts)


def connect(path=DB):
    require(Path(path).is_file(), "Run python -m khitan build first.")
    con = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA query_only=ON")
    return con
