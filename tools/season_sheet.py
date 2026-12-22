"""Draw the published 23 checks from local source copies."""

import sys
from contextlib import ExitStack
from pathlib import Path

import pymupdf as fitz
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from khitan.core import index, read
from khitan.season import BASE, OUT
from khitan.sources import checked, selected


def main():
    tab = read(BASE / "columns.tsv")
    refs = index(selected("gather-scan"), "id")
    page = Image.new("RGB", (6 * 154, ((len(tab) + 5) // 6) * 275), "#ebefed")
    d = ImageDraw.Draw(page)
    with ExitStack() as stack:
        books = {
            k: stack.enter_context(fitz.open(checked(refs[k]))) for k in sorted({r["ref"] for r in tab})
        }
        for i, r in enumerate(tab):
            s = max(float(r[x + "_size"]) for x in ("c", "d"))
            x, y, u, v = (float(r[f]) for f in ("c_x", "c_y", "d_x", "d_y"))
            a = books[r["ref"]][int(r["page"]) - 1]
            box = (
                fitz.Rect(min(x, u) - 1.85 * s, y - 2.25 * s, max(x, u) + 1.85 * s, v + 2.05 * s)
                & a.rect
            )
            scale = min(148 / box.width, 244 / box.height)
            pic = a.get_pixmap(matrix=fitz.Matrix(scale, scale), clip=box, colorspace=fitz.csGRAY)
            X, Y = (i % 6) * 154, (i // 6) * 275
            page.paste(Image.frombytes("L", (pic.width, pic.height), pic.samples), (X, Y + 24))
            d.text(
                (X + 2, Y + 3),
                r["rank"] + " " + r["ref"] + " p" + r["page"],
                "#0d3836",
                font=ImageFont.load_default(size=15),
            )
            for cx, cy in [(x, y), (u, v)]:
                px = X + cx * scale - pic.x
                py = Y + 24 + cy * scale - pic.y
                for h in (-1, 1):
                    d.line(
                        (px + h * s * scale * 1.16, py, px + h * s * scale * 1.54, py),
                        fill="#a43021",
                        width=3,
                    )
    OUT.mkdir(exist_ok=True, parents=True)
    page.save(OUT / "columns.png")


if __name__ == "__main__":
    main()
