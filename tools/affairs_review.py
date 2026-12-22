"""Contact sheets for two explicitly ranked searches. Inspect the source before assigning labels."""

import sys
from collections import defaultdict
from contextlib import ExitStack
from pathlib import Path

import pymupdf as fitz
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from khitan.core import DATA, LOCAL, index, read, require
from khitan.sources import checked, selected

BASE = DATA / "studies/affairs"
OUT = LOCAL / "affairs"


def main():
    pages = index(selected("gather-scan"), "id")
    keep = defaultdict(list)
    for r in read(BASE / "peak.tsv"):
        if r["word"] in ("262-244-254", "262-244-254-341"):
            keep[r["word"]].append(r)
    OUT.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        docs = {}
        for word, rows in keep.items():
            require(len(rows) == 20, word)
            sheet = Image.new("L", (1030, 928), 233)
            draw = ImageDraw.Draw(sheet)
            for j, r in enumerate(rows):
                source = r["ref"]
                if source not in docs:
                    docs[source] = stack.enter_context(fitz.open(checked(pages[source])))
                page = docs[source][int(r["page"]) - 1]
                x, y, size = [float(r[k]) for k in ("x", "y", "size")]
                box = fitz.Rect(x - 1.85 * size, y - 1.95 * size, x + 1.85 * size, y + 1.95 * size)
                zoom = min(22, 50 / size)
                pix = page.get_pixmap(clip=box, matrix=fitz.Matrix(zoom, zoom), colorspace=fitz.csGRAY)
                im = Image.frombytes("L", (pix.width, pix.height), pix.samples)
                left, upper = (j % 5) * 206, (j // 5) * 232
                draw.text(
                    (left + 5, upper + 1),
                    " ".join([r["rank"], source, r["page"], r["score"]]),
                    font=ImageFont.load_default(size=14),
                    fill=0,
                )
                sheet.paste(im, (left + (206 - im.width) // 2, upper + 20 + (204 - im.height) // 2))
            sheet.save(OUT / ("review-" + word + ".png"))


if __name__ == "__main__":
    main()
