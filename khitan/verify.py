"""Validation of the public edition, independent of source documents."""

from collections import Counter

from .core import (
    APP,
    CAT,
    CORPUS,
    DATA,
    ROOT,
    from_num,
    index,
    number,
    position,
    read,
    require,
    sha,
    signs,
)


def verify(manifest=True):
    checks = 0
    if manifest:
        names = set()
        for line in (ROOT / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
            h, filename = line.split("  ", 1)
            p = ROOT / filename
            require(p.is_file() and ROOT in p.resolve().parents and filename not in names, filename)
            require(sha(p) == h, f"changed file: {filename}")
            names.add(filename)
        require(
            {
                p.relative_to(ROOT).as_posix()
                for p in DATA.rglob("*")
                if p.is_file() and not p.name.startswith(".")
            }
            <= names,
            "unlisted data file",
        )
        checks = len(names)

    items = index(read(CAT / "items.tsv"), "id")
    sources = index(read(CAT / "sources.tsv"), "id")
    images = index(read(CAT / "images.tsv"), "image")
    links = read(CAT / "links.tsv")
    attached = set()
    for r in links:
        require(r["ref"] in sources and r["key"] in items, r)
        attached.add(r["key"])
        if r["start"]:
            size = sources[r["ref"]]["pages"]
            require(1 <= int(r["start"]) <= int(r["end"] or r["start"]) <= int(size), r)
    for row in images.values():
        require(row["key"] in items and row["source"].startswith("https://"), row["image"])
        attached.add(row["key"])
    for row in read(CAT / "relations.tsv"):
        require(row["a"] in items and row["b"] in items, row)
    require(set(items) == attached, "item without source")
    for row in read(CORPUS / "sources.lock.tsv"):
        require(row["sha256"] == sources[row["id"]]["sha256"], row)
    docs = index(read(CORPUS / "documents.tsv"), "doc")
    for row in docs.values():
        require(row["key"] in items and row["source_id"] in sources, row["doc"])
    require(sum(int(r["slots"]) for r in docs.values()) == 21234, "wrong source size")
    require(len(signs()) == 472 and number("𘯡𘯢") == "174-175" and number("𘲌") == "119", "mapping")

    changes = read(APP / "changes.tsv")
    locs = {position(x) for x in changes}
    require(len(locs) == len(changes), "duplicate patch")
    counts = Counter(r["layer"] for r in changes)
    require(counts == {"restore": 2014, "pair": 154, "append": 155, "mask": 2}, counts)
    for r in changes:
        require(r["doc"] in docs and r["ref"] in sources, position(r))
        if r["before"]:
            require(number(from_num(r["before"])) == r["before"], position(r))
        require(number(from_num(r["after"])) == r["after"], position(r))
        if r["action"] == "行末补入":
            require(r["table_reading"] == r["index_reading"] == r["after"], position(r))
        if r["rect"]:
            x, y, x1, y1 = map(float, r["rect"].split(","))
            require(x < x1 and y < y1 and 1 <= int(r["page"]) <= int(sources[r["ref"]]["pages"]), r)
    proposed = [r["addr"] for r in read(APP / "zhun" / "zchosen.tsv") if r["grade"] == "?"]
    require(proposed == ["15.0+", "20.0+", "34.13+"], "wrong proposed insertions")
    require(len(read(APP / "zhun" / "zfinal.tsv")) == 1430, "wrong print size")
    require(
        {position(x) for x in changes if x["layer"] == "pair"}
        == {position(x) for x in read(APP / "pair_audit.tsv") if x["v5"] != x["applied"]},
        "pair locations differ",
    )
    require(all(n not in locs for n in [("Ye", 9, 29), ("Hu", 36, 18)]), "hypothesis leak")
    return {
        "checked_files": checks,
        "items": len(items),
        "sources": len(sources),
        "images": len(images),
        "links": len(links),
        "documents": len(docs),
        "edits": counts,
        "unresolved_large": proposed,
    }
