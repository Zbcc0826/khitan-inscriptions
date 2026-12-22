"""Recheck the two proposed boundaries directly on twelve native image strips of WuZhun p. 35."""

import io
import sys
from itertools import groupby, product
from pathlib import Path

import pymupdf as fitz
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from khitan.core import APP, CORPUS, DATA, LOCAL, index, read, require, write
from khitan.sources import checked


def witness():
    spec = index(read(CORPUS / "sources.lock.tsv"), "id")["WuZhun"]
    img = Image.new("L", (1501, 1572))
    with fitz.open(checked(spec)) as pdf:
        strips = sorted(pdf[34].get_image_info(xrefs=True), key=lambda r: r["bbox"][1])
        require(len(strips) == 12, "Unexpected layout")
        for i, t in enumerate(strips):
            crop = Image.open(io.BytesIO(pdf.extract_image(t["xref"])["image"])).convert("L")
            require(crop.size == (1501, 131), i)
            img.paste(crop, (0, 131 * i))
    return img


def direct(img, rows):
    # Fixed centres, no use of fitted ink boxes, template scores, labels or proposed borders.
    for threshold, width, shift, minimum in product(
        [85, 100, 115, 130, 145], [20, 24, 28], [-2, 0, 2], [2, 3, 4]
    ):
        for at in ["19.21", "30.23"]:
            k = next(i for i, r in enumerate(rows) if r["addr"] == at)
            distances = []
            for a, b in zip(rows[k - 1 : k + 5], rows[k : k + 6], strict=True):
                mid = round((float(a["x"]) + float(b["x"])) / 2) + shift
                y0, y1 = round(float(a["y"])), round(float(b["y"]))
                light = [
                    sum(img[x, y] >= threshold for x in range(mid - width // 2, mid + width // 2))
                    for y in range(y0, y1)
                ]
                # Longest stretch with fewer than the minimum number of light pixels.
                gaps = [len(list(g)) for bit, g in groupby(t < minimum for t in light) if bit]
                distances.append(max(gaps, default=0))
            scores = {n: min(distances[0], distances[n]) - max(distances[1:n]) for n in range(2, 6)}
            high = max(scores.values())
            yield dict(
                level=threshold,
                width=width,
                shift=shift,
                minimum=minimum,
                at=at,
                gaps=" ".join(map(str, distances)),
                two=scores[2],
                three=scores[3],
                four=scores[4],
                five=scores[5],
                best=" ".join(str(k) for k in scores if scores[k] == high),
                value=high,
            )


if __name__ == "__main__":
    image = witness()
    result = list(direct(image.load(), read(APP / "zhun/zchosen.tsv")))
    (LOCAL / "affairs").mkdir(parents=True, exist_ok=True)
    out = LOCAL / "affairs/blanks.tsv"
    write(out, result)
    base = DATA / "studies/affairs/blanks.tsv"
    if base.exists():
        require(read(out) == read(base), "Check pixel thresholds and source images")
    print(out.name, len(result))
