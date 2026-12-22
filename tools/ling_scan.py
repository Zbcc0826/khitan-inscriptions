"""Repeat the exploratory handwritten/printed search and verify the reviewed frame locations."""

from argparse import ArgumentParser
from contextlib import ExitStack
from pathlib import Path

import pymupdf
from kss_tiles import reader
from PIL import Image, ImageDraw, ImageFont
from tiles_scan import scan, widths

from khitan.core import DATA, LOCAL, index, read, require, sha, write
from khitan.endings import CUTOFF, HERE, QUERIES
from khitan.sources import checked, selected


def keep(raw):
    return sorted(
        (r for r in raw if r["word"] in QUERIES and float(r["score"]) > CUTOFF),
        key=lambda r: (r["ref"], int(r["page"]), r["word"], int(r["n"])),
    )


def run(pages):
    locks = index(selected("gather-scan"), "id")
    model = reader()
    with ExitStack() as stack:
        books = {}
        for i, (k, pg) in enumerate(pages):
            if k not in books:
                books[k] = stack.enter_context(pymupdf.open(checked(locks[k])))
            for rec in scan(books[k], model, [(pg, widths(k, pg))], QUERIES):
                yield dict(
                    zip(("ref", "page", "word", "n", "score", "x", "y", "size"), (k, *rec), strict=True)
                )
            if i % 50 == 0:
                print(i + 1, "/", len(pages), flush=True)


DIGEST = "3c87700a67d3b04a8a07b18bb74c743f830c4f8cf48d3de647fa6fa00d60a6e3"


def sheet(expected):
    cols = 5
    locks = index(selected("gather-scan"), "id")
    canvas = Image.new("RGB", (cols * 232, 306 * ((len(expected) + cols - 1) // cols)), "#f5f4f0")
    pen = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=13)
    with ExitStack() as stack:
        docs = {}
        for i, r in enumerate(expected):
            k = r["ref"]
            if k not in docs:
                docs[k] = stack.enter_context(pymupdf.open(checked(locks[k])))
            page = docs[k][int(r["page"]) - 1]
            x, y, b = [float(r[j]) for j in ("x", "y", "size")]
            rect = pymupdf.Rect(x - 3.1 * b, y - 4.8 * b, x + 3.1 * b, y + 6.2 * b) & page.rect
            require(not rect.is_empty, r)
            scale = min(211 / rect.width, 244 / rect.height)
            pix = page.get_pixmap(
                matrix=pymupdf.Matrix(scale, scale), clip=rect, colorspace=pymupdf.csGRAY, alpha=False
            )
            ip = Image.frombytes("L", (pix.width, pix.height), pix.samples)
            left = 232 * (i % cols)
            top = 306 * (i // cols)
            u = left + (232 - ip.width) // 2
            v = top + 24
            canvas.paste(ip, (u, v))
            cy = v + round(y * scale - pix.y)
            pen.line((u - 8, cy, u + 3, cy), fill="#942e1b", width=3)
            pen.text(
                (left + 11, top + 4),
                f"#{i + 1}   {k} p.{r['page']}   ({x:.0f}, {y:.0f})",
                font=font,
                fill="#1d4943",
            )
            pen.text((left + 11, top + 275), f"{r['word']}   rank {r['n']}", font=font, fill="#1d4943")
    where = LOCAL / "studies/ling/frames.png"
    where.parent.mkdir(exist_ok=True, parents=True)
    canvas.save(where)
    print(where)


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument(
        "--sheet", action="store_true", help="Make local thumbnails at reviewed coordinates, then exit."
    )
    cli.add_argument(
        "--all-pages",
        action="store_true",
        help="Use all 1,150 pages, including those with zero retained hits.",
    )
    cli.add_argument(
        "--tsv", type=Path, help="Recheck a local, complete set of raw ranks without rescanning."
    )
    args = cli.parse_args()
    expected = read(HERE / "frames.tsv")
    if args.sheet:
        require(not (args.tsv or args.all_pages), "Use --sheet separately")
        return sheet(expected)
    pages = [(r["ref"], int(r["page"])) for r in read(DATA / "studies/gather/pages.tsv")]
    require(len(set(pages)) == len(pages) == 1150, "Different page set")
    if not args.all_pages:
        requested = {(r["ref"], int(r["page"])) for r in expected}
        pages = [r for r in pages if r in requested]
    if args.tsv:
        require(
            args.all_pages and sha(args.tsv) == DIGEST,
            "Only the locked full local raw scan can be checked from cache",
        )
        found = keep(read(args.tsv))
    else:
        # The upstream peak cutoff (-8) allows any page-word pair to return zero rows.
        # Checking only pages in the cache could hide omitted pages. Always scan the requested set.
        rows = list(run(pages))
        if args.all_pages:
            cache = LOCAL / "studies/ling" / "raw.tsv"
            write(cache, rows)
            print("raw", len(rows), sha(cache))
        found = keep(rows)
    require(found, "No results")
    p = LOCAL / "studies/ling" / "scan.tsv"
    write(p, found)
    require(len(found) == len(expected), "Different number of retained frames")
    for x, y in zip(found, expected, strict=True):
        require(
            all(str(x[k]) == str(y[k]) for k in ("ref", "page", "word", "n"))
            and all(abs(float(x[k]) - float(y[k])) <= 0.01 for k in ("score", "x", "y", "size")),
            (x, y),
        )
    print(
        len(found),
        "retained frames on",
        len(pages),
        "pages match. No reading is inferred by this check.",
    )


if __name__ == "__main__":
    main()
