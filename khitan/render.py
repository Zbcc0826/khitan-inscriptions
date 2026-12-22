"""Inspect the supplied edition locally. No public images are generated."""

from .core import CORPUS, LOCAL, SOURCES, index, read, require
from .query import evidence
from .sources import checked


def render(con, doc, line, slot, folder=SOURCES, zoom=3):
    try:
        import pymupdf as mupdf
    except ImportError:
        raise ValueError("Install requirements-small.txt to render local evidence.") from None
    require(1 <= zoom <= 8, "zoom 1..8")
    ev = evidence(con, doc, line, slot)
    entry = None
    for table, name, page in (
        ("changes", "ref", "page"),
        ("printed_positions", "source", "page"),
        ("pair_audit", "edition", "PDF"),
    ):
        if ev.get(table) and ev[table][0]["rect"]:
            r = ev[table][0]
            entry = r[name], int(r[page]), r["rect"]
            break
    if ev.get("wu_positions"):
        r = ev["wu_positions"][0]
        entry = "al450", int(r["page"]), r["rect"]
    if ev.get("ye_positions"):
        parts = ev["ye_positions"]
        boxes = [list(map(float, r["rect"].split(","))) for r in parts]
        b = [f(x) for f, x in zip((min, min, max, max), zip(*boxes))]
        entry = "Yeluniangzi", int(parts[0]["page"]), ",".join(map(str, b))
    if ev.get("zfinal"):
        r = ev["zfinal"][0]
        entry = "WuZhun", int(r["pdf"]), r["box"]
    require(entry, "No measured print box here. Review references or use the large-script coordinates.")
    ref, page, rect = entry
    locks = index(read(CORPUS / "sources.lock.tsv"), "id")
    require(doc.isascii() and doc.isalnum(), "bad document name")
    base = LOCAL / "images"
    base.mkdir(parents=True, exist_ok=True)
    dest = base / f"{doc}-{line}-{slot}.png"
    with mupdf.open(checked(locks[ref], folder)) as book:
        x, y, x1, y1 = map(float, rect.split(","))
        pad = 0.15 * max(x1 - x, y1 - y)
        box = mupdf.Rect(x - pad, y - pad, x1 + pad, y1 + pad) & book[page - 1].rect
        require(not box.is_empty and box.width * box.height * zoom**2 < 16000000, "invalid box")
        pix = book[page - 1].get_pixmap(
            clip=box, matrix=mupdf.Matrix(zoom, zoom), colorspace=mupdf.csGRAY
        )
        pix.save(dest)
    return dict(
        path=str(dest.relative_to(LOCAL.parent)),
        page=page,
        rect=rect,
        width=pix.width,
        height=pix.height,
        source=ref,
    )
