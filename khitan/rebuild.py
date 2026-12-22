"""Assemble the 25-document small-script snapshots, without redistributing source texts."""

import json
from collections import defaultdict
from pathlib import Path

from .core import (
    APP,
    CORPUS,
    FIELDS,
    LOCAL,
    SOURCES,
    from_num,
    index,
    legible,
    metrics,
    number,
    position,
    read,
    require,
    write,
)
from .drawings import signature
from .sources import check_group


def groups(seq, key, tolerance):
    last, result = None, []
    for item in sorted(seq, key=key):
        x = key(item)
        if last is None or x - last > tolerance:
            result.append([])
        result[-1].append(item)
        last = x
    return result


def typeset_wu(page, codes):
    """Column right to left, block top to bottom, signs left to right on each tier."""
    gl = [
        (x, y, gid)
        for run in page.get_texttrace()
        if run["font"] == "EUDC"
        for _, gid, (x, y), _ in run["chars"]
    ]
    by_y = lambda t: t[1]
    out = {}
    for col, glyphs in enumerate(groups(gl, lambda t: -t[0], 23.4), 1):
        for slot, block in enumerate(groups(glyphs, by_y, 20.6), 1):
            ordered = [g for line in groups(block, by_y, 4.0) for g in sorted(line, key=lambda t: t[0])]
            out[col, slot] = "".join(codes[gid] for _, _, gid in ordered)
    return out


def wu(doc):
    ids = {int(i["gid"]): from_num(i["cwj"]) for i in read(CORPUS / "wu_glyphs.tsv")}
    pages = {}
    for row in read(CORPUS / "wu_positions.tsv"):
        pg = int(row["page"])
        if pg not in pages:
            pages[pg] = typeset_wu(doc[pg - 1], ids)
        addr = int(row["column"]), int(row["place"])
        yield position(row), pages[pg].pop(addr)
    require(not any(pages.values()), "extra Wu glyphs, different PDF layout?")


def ye(doc):
    lut = {r["fingerprint"]: from_num(r["cwj"]) for r in read(CORPUS / "ye_outlines.tsv")}
    cells, pages = defaultdict(list), {}
    for r in read(CORPUS / "ye_positions.tsv"):
        pg = int(r["page"])
        if pg not in pages:
            pages[pg] = doc[pg - 1].get_drawings()
        drawing = pages[pg][int(r["path"])]
        fp = signature(drawing)
        require(
            fp in lut, f"unknown vector outline page {pg}, path {r['path']}. Check PyMuPDF version."
        )
        c = from_num(r["override"]) if r["override"] else lut[fp]
        slot = ("Ye", int(r["line"]), int(r["slot"]))
        require(len(cells[slot]) + 1 == int(r["part"]), f"sign order: {slot}")
        cells[slot].append(c)
    for k, symbols in cells.items():
        yield k, "".join(symbols)


def raw(files):
    try:
        import pymupdf
    except ImportError:
        raise ValueError(
            "To rebuild, install requirements-small.txt in a virtual environment."
        ) from None
    docs = read(CORPUS / "documents.tsv")
    data = json.loads(files["dbLab"].read_text(encoding="utf8"))
    require(data["schema_version"] == "corpus_v5_ceiling", "wrong JSON format")
    cells = {}
    skipped = []
    for d in docs:
        if d["source_id"] != "dbLab":
            continue
        for line in data["documents"][d["original_id"]]["lines"]:
            j = int(line["line_no"])
            if line.get("duplicate_line_candidate"):
                skipped.append((d["doc"], j))
                continue
            for k, token in enumerate(line["tokens_with_gaps"], 1):
                cells[d["doc"], j, k] = token
    require(skipped == [("Xuan", 2)], "unexpected v5 duplicates")
    for source, parser in [("al450", wu), ("Yeluniangzi", ye)]:
        with pymupdf.open(files[source]) as book:
            for key, glyphs in parser(book):
                require(key not in cells, f"duplicate address: {key}")
                cells[key] = glyphs
    return cells


def apply(values, edits):
    """Precondition every operation on its before-value. Additions never shift a base slot."""
    cells = values.copy()
    for r in edits:
        key = position(r)
        before = r["before"]
        if r["layer"] == "append":
            require(not before and key not in cells, f"cannot append at {key}")
            require((key[0], key[1], key[2] - 1) in cells, f"gap before {key}")
        else:
            require(key in cells and number(cells[key]) == before, f"before mismatch {key}")
        cells[key] = from_num(r["after"])
    return cells


def assemble(start):
    """Yield all seven layers, reconstructed independently from the same raw state."""
    docs = index(read(CORPUS / "documents.tsv"), "doc")
    order = {doc: i for i, doc in enumerate(docs)}
    changes = read(APP / "changes.tsv")
    slots = {position(r): r for r in changes}
    require(len(changes) == len(slots), "two edits on the same position")
    boxes = {position(r): r["page"] + "," + r["rect"] for r in read(APP / "printed_positions.tsv")}
    by_layer = defaultdict(list)
    for r in changes:
        by_layer[r["layer"]].append(r)
    pair = by_layer["pair"]
    base = pair + by_layer["mask"]
    restores = by_layer["restore"]
    per_snapshot = {
        "raw": [],
        "gao": [r for r in pair if r["doc"] == "Gao"],
        "pair": pair,
        "base": base,
        "top1": base + [r for r in restores if r["top1"] == "1"],
        "full": base + restores,
        "extended": base + restores + by_layer["append"],
    }
    expected = index(read(CORPUS / "snapshots.tsv"), "layer")
    for label, edits in per_snapshot.items():
        values = apply(start, edits)
        updates = {position(r): r for r in edits}
        rows = []
        for key in sorted(values, key=lambda k: (order[k[0]], *k[1:])):
            n, j, k = key
            t, doc = values[key], docs[n]
            edit = updates.get(key, {})
            origin = "1985 外" if edit.get("layer") == "append" else doc["source_id"]
            rows.append(
                dict(
                    doc=n,
                    line=str(j),
                    slot=str(k),
                    work=doc["holdout"],
                    edition=str(j - 1 if n == "Xuan" and j >= 3 else j),
                    num=number(t),
                    token=t,
                    ok=str(int(legible(t))),
                    origin=origin,
                    status=edit.get("action", "底表"),
                    wtab=edit.get("table_reading", ""),
                    itab=edit.get("index_reading", ""),
                    box=boxes.get(key, ""),
                )
            )
        stat = metrics(rows)
        for col, v in stat.items():
            require(str(v) == expected[label][col], f"{label} differs in {col}: {v}")
        yield label, rows, stat


def rebuild(folder=SOURCES, output=LOCAL / "layers"):
    files = check_group("small", folder)
    versions = list(assemble(raw(files)))
    for name, rows, _ in versions:
        write(Path(output) / (name + ".tsv"), rows, FIELDS)
    return {k: metrics for k, _, metrics in versions}
