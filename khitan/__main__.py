"""Stable JSON interface, run from the directory containing README.md."""

import json
import sqlite3
import subprocess
import sys
from argparse import ArgumentParser
from contextlib import closing
from pathlib import Path

from . import __version__, query
from .core import CORPUS, DB, SOURCES, index, read, require
from .database import build, connect
from .ingest import CUSTOM, install
from .rebuild import rebuild
from .render import render
from .sources import check_group, fetch
from .studies import run, screen
from .verify import verify


def parser():
    cmd = ArgumentParser(prog="python -m khitan", description="Khitan research kit · 契丹文字研究工具")
    cmd.add_argument("--version", action="version", version=__version__)
    cmd.add_argument("--db", type=Path, default=DB, help="local SQLite path")
    cmd.add_argument("--pretty", action="store_true", help="indent JSON")
    subs = cmd.add_subparsers(dest="cmd", required=True)
    subs.add_parser("verify", help="verify public files, references, positioning and checksums")
    for name in ("fetch", "check-files"):
        p = subs.add_parser(name, help="download or verify a locked source group")
        p.add_argument(
            "group",
            choices=[
                "small",
                "large",
                "evidence",
                "burial",
                "finder",
                "nu",
                "gather",
                "gather-scan",
                "ling",
                "shape",
            ],
        )
        p.add_argument("--dir", type=Path, default=SOURCES)
        if name == "fetch":
            p.add_argument("--curl", action="store_true", help="use system curl with TLS checks")
    p = subs.add_parser("rebuild", help="reconstruct the seven frozen small-script snapshots")
    p.add_argument("--dir", type=Path, default=SOURCES)
    p = subs.add_parser("build", help="compile SQLite. By default include only the public release")
    p.add_argument("--layer", choices=list(index(read(CORPUS / "snapshots.tsv"), "layer")))
    p.add_argument("--with-local", action="store_true", help="also import local/additions/*.json")
    p = subs.add_parser("add", help="validate and copy one JSON edition into local/additions/")
    p.add_argument("file", type=Path)
    p.add_argument("--check", action="store_true", help="validate without writing")
    p = subs.add_parser("catalog", help="list or find objects by name or alias")
    p.add_argument("text", nargs="?", default="")
    p.add_argument("--script", choices=("小字", "大字", "汉文", "辨伪", "待分"))
    p = subs.add_parser("item", help="return an object, its sources, images and relations")
    p.add_argument("id")
    p = subs.add_parser("study", help="reproduce a study on frozen reference layers")
    p.add_argument(
        "name",
        choices=[
            "119",
            "pair",
            "343",
            "children",
            "burial",
            "nu",
            "gather",
            "ling",
            "affairs",
            "fortune",
            "season",
            "all",
        ],
    )
    for name in ("evidence", "render"):
        p = subs.add_parser(name, help="look up one position or crop the original PDF to local/images/")
        p.add_argument("doc")
        p.add_argument("line", type=int)
        p.add_argument("slot", type=int)
        if name == "render":
            p.add_argument("--dir", type=Path, default=SOURCES)
            p.add_argument("--zoom", type=int, default=3)
    for name in ("search", "freq", "screen"):
        p = subs.add_parser(
            name,
            help={
                "search": "whole-block concordance",
                "freq": "complete n-grams",
                "screen": "test fixed motifs against a separate small-script set",
            }[name],
        )
        p.add_argument("--doc")
        p.add_argument(
            "--scope",
            choices=["reference", "added", "combined", "example"],
            default="added" if name == "screen" else "reference",
        )
        if name == "screen":
            continue
        p.add_argument("--script", choices=["small", "large"], default="small")
        p.add_argument(
            "--across", action="store_true", help="allow consecutive lines of a complete text"
        )
        p.add_argument("--limit", type=int, default=30)
        if name == "search":
            p.add_argument("pattern", help='quote block sequences, e.g. "280 262 119"')
            p.add_argument("--window", type=int, default=2)
            p.add_argument(
                "--uncertain", action="store_true", help="include weak large-script shape candidates"
            )
        else:
            p.add_argument("--width", type=int, default=1)
    return cmd


def dispatch(a):
    if a.cmd == "verify":
        return verify()
    if a.cmd == "fetch":
        return fetch(a.group, a.dir, a.curl)
    if a.cmd == "check-files":
        return {"verified": list(check_group(a.group, a.dir))}
    if a.cmd == "add":
        return install(a.file, check_only=a.check)
    if a.cmd == "rebuild":
        return rebuild(a.dir)
    if a.cmd == "build":
        require(a.db.suffix in (".db", ".sqlite", ".sqlite3"), "use a dedicated database path")
        require(CORPUS.parent not in a.db.resolve().parents, "do not write to the public data folder")
        if a.db.exists():
            with closing(connect(a.db)) as db:
                require(
                    db.execute("SELECT count(*) FROM metadata WHERE name='small_layer'").fetchone()[0]
                    == 1,
                    "existing file is not a project database",
                )
        return build(a.db, a.layer, CUSTOM if a.with_local else None)
    if a.cmd == "study":
        return run(a.name)
    with closing(connect(a.db)) as con:
        if a.cmd == "catalog":
            return query.catalog(con, a.text, a.script)
        if a.cmd == "item":
            return query.item(con, a.id)
        if a.cmd == "evidence":
            return query.evidence(con, a.doc, a.line, a.slot)
        if a.cmd == "render":
            return render(con, a.doc, a.line, a.slot, a.dir, a.zoom)
        if a.cmd == "screen":
            return screen(con, a.scope, a.doc)
        require(1 <= a.limit <= 1000000, "limit 1..1000000")
        rows = query.corpus(con, a.script, a.scope, a.doc)
        if a.cmd == "search":
            hits = query.concordance(rows, a.script, a.pattern, a.across, a.window, a.uncertain)
        else:
            hits = query.frequency(rows, a.width, a.across)
        layer = con.execute("SELECT value FROM metadata WHERE name='small_layer'").fetchone()[0]
        return dict(
            script=a.script,
            scope=a.scope,
            layer=layer if a.script == "small" else "large",
            total=len(hits),
            showing=min(a.limit, len(hits)),
            results=hits[: a.limit],
        )


def main():
    args = parser().parse_args()
    try:
        result = dispatch(args)
        print(json.dumps(result, ensure_ascii=False, indent=2 if args.pretty else None))
    except (ValueError, KeyError, OSError, sqlite3.Error, subprocess.CalledProcessError) as e:
        print(json.dumps({"error": str(e), "command": args.cmd}, ensure_ascii=False), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
