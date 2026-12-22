"""Check references and render measured witness windows into local/images/burial, never fetch."""

import sys
from argparse import ArgumentParser
from contextlib import ExitStack
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from khitan.burial import HERE
from khitan.core import CORPUS, LOCAL, SOURCES, atomic, index, read, require
from khitan.sources import checked


def render(ids, folder=SOURCES, zoom=4):
    import pymupdf as pdf

    bounds = index(read(HERE / "locations.tsv"), "id")
    require(1 <= zoom <= 10, "zoom between 1 and 10")
    locks = index(read(CORPUS / "sources.lock.tsv"), "id")
    require(set(ids) <= set(bounds), "Unknown witness. See locations.tsv")
    opened = {}
    with ExitStack() as stack:
        for code in ids or bounds:
            row = bounds[code]
            name = row["ref"]
            if name not in opened:
                opened[name] = stack.enter_context(pdf.open(checked(locks[name], folder)))
            page = opened[name][int(row["page"]) - 1]
            clip = pdf.Rect(*map(float, row["rect"].split(",")))
            require(not clip.is_empty and page.rect.contains(clip), code)
            require(code.isascii() and code.isalnum(), code)
            scale = min(zoom, (12_000_000 / clip.get_area()) ** 0.5)
            mat = pdf.Matrix(scale, scale).prerotate(-int(row["ccw"]))
            px = page.get_pixmap(matrix=mat, clip=clip, colorspace=pdf.csGRAY)
            path = LOCAL / "images" / "burial" / (code + ".png")
            with atomic(path) as temp:
                temp.write_bytes(px.tobytes("png"))
            print(f"{code}\t{name}\tPDF {row['page']}\t{row['what']}")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("ids", nargs="*", help="e.g. ZhenBP YongDetail, default all")
    parser.add_argument("--dir", type=Path, default=SOURCES)
    parser.add_argument("--zoom", type=int, default=4)
    args = parser.parse_args()
    render(args.ids, args.dir, args.zoom)
