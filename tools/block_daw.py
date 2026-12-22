"""Score the fixed 1,150-page set for one sign. Rankings are leads for a human reader."""

import sys
from argparse import ArgumentParser
from collections import defaultdict
from contextlib import ExitStack
from pathlib import Path

import pymupdf as fitz
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from block_net import BASE, OUT, TILES, load, rerank, sort_key

from khitan.core import DATA, index, read, require, write
from khitan.sources import checked, selected


def identity(t):
    return t["ref"], int(t["page"]), int(t["n"])


def getrows():
    pages = defaultdict(list)
    for r in read(TILES / "full.tsv"):
        if r["word"] == "119":
            pages[(r["ref"], int(r["page"]))].append(r)
    require(
        set(pages) == {(r["ref"], int(r["page"])) for r in read(DATA / "studies/gather/pages.tsv")},
        "Need all 1,150 selected pages",
    )
    for part in pages.values():
        require([int(r["n"]) for r in part] == [1, 2, 3, 4, 5, 6, 7], "Missing original ranks")
    return pages


def scan():
    pages = getrows()
    books = index(selected("gather-scan"), "id")
    model = load(BASE / "weights.tsv")
    hits = []
    with ExitStack() as stack:
        docs = {}
        for i, ((ref, pg), part) in enumerate(pages.items()):
            if ref not in docs:
                docs[ref] = stack.enter_context(fitz.open(checked(books[ref])))
            hits.extend(rerank(docs[ref][pg - 1], part, model))
            if i % 150 == 0:
                print(i + 1, "of", len(pages), flush=True)
    old = {
        identity(t): i
        for i, t in enumerate(sorted(hits, key=lambda t: (-float(t["score"]), *identity(t))), 1)
    }
    new = sorted(hits, key=lambda t: (*sort_key(t), t["ref"]))
    report = [dict(before=old[identity(r)], after=i, **r) for i, r in enumerate(new, 1)]
    write(OUT / "daw.tsv", report)
    write(OUT / "first.tsv", report[:100])
    if (BASE / "first.tsv").exists():
        require(read(OUT / "first.tsv") == read(BASE / "first.tsv"), "Top 100 differs")
    return report


def picture(rows, n):
    locks = index(selected("gather-scan"), "id")
    cols = 8
    tile = 153
    h = 237
    canvas = Image.new("RGB", (cols * tile, h * ((len(rows) + cols - 1) // cols)), "#f1f4f0")
    pen = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=13)
    with ExitStack() as stack:
        books = {}
        for i, r in enumerate(rows):
            k = r["ref"]
            if k not in books:
                books[k] = stack.enter_context(fitz.open(checked(locks[k])))
            pg = books[k][int(r["page"]) - 1]
            x, y, b = map(float, (r["x"], r["y"], r["size"]))
            rect = fitz.Rect(x - 2.6 * b, y - 3.95 * b, x + 2.6 * b, y + 3.95 * b) & pg.rect
            sc = min((tile - 17) / rect.width, (h - 40) / rect.height)
            p = pg.get_pixmap(clip=rect, matrix=fitz.Matrix(sc, sc), colorspace=fitz.csGRAY)
            im = Image.frombytes("L", (p.width, p.height), p.samples)
            u, v = (i % cols) * tile, (i // cols) * h
            dx = u + (tile - p.width) // 2
            canvas.paste(im, (dx, v + 19))
            yc = v + 19 + round(y * sc - p.y)
            pen.line((dx - 7, yc, dx + 1, yc), fill="#a7341d", width=3)
            pen.text((u + 4, v + 2), f"#{r['after']}  {k}  {r['page']}", font=font, fill="#2a4d4b")
            pen.text((u + 4, v + h - 18), f"{r['before']}   {x:.0f},{y:.0f}", font=font, fill="#382e2a")
    where = OUT / f"daw{n:03}.png"
    canvas.save(where)
    print(where.name)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument(
        "--sheet",
        action="store_true",
        help="Draw the first hundred using the frozen coordinates, without running the ranker.",
    )
    args = p.parse_args()
    OUT.mkdir(exist_ok=True, parents=True)
    if args.sheet:
        records = read(BASE / "first.tsv")
        for j in range(0, len(records), 56):
            picture(records[j : j + 56], j + 1)
    else:
        print("ranked", len(scan()), "candidates")
