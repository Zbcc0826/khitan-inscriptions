"""Locate printed rules geometrically and export reference crops to local storage only."""

import sys
from contextlib import ExitStack
from pathlib import Path

import pymupdf as fitz

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from khitan.core import APP, CORPUS, DATA, LOCAL, index, read, require, write
from khitan.sources import checked

BASE = DATA / "studies/affairs"
OUT = LOCAL / "affairs"

# One-based PDF page, PDF points, left/top/right/bottom. These are manual indications,
# including contextual space. They are not training labels or facsimiles in the repo.
DETAILS = [
    ("short", "WuZhun", 31, "19.21–23", (283, 296, 367, 332)),
    ("long", "WuZhun", 32, "30.23–26", (72, 556, 156, 592)),
    ("other_next", "WuZhun", 33, "32.18", (229, 140, 315, 176)),
    ("year", "WuZhun", 31, "19.31–33", (106, 333, 165, 369)),
    ("title", "WuZhun", 33, "31.13–15", (221, 62, 280, 98)),
    ("title_short", "WuZhun", 30, "12.38–39", (182, 333, 241, 369)),
    ("years_generations", "WuZhun", 33, "35.3–7", (149, 374, 232, 408)),
    ("nameS", "WuZhun", 17, "Xiao Chala 1", (126, 123, 172, 135)),
    ("nameL", "WuZhun", 17, "Liuyin 3", (384, 122, 422, 136)),
    ("d", "WuZhun", 19, "A.16", (87, 356, 134, 371)),
    ("s", "WuZhun", 20, "A.34", (87, 250, 134, 264)),
    ("er", "WuZhun", 20, "A.30", (87, 179, 134, 195)),
    ("Zhong", "al116", 611, "Zhong 25.3", (852, 549, 943, 645)),
    ("Hong", "al350", 8, "Hong 28", (209, 266, 232, 307)),
    ("Nu", "al408", 4, "Nu 16", (380, 199, 401, 240)),
    ("JUt", "al450", 191, "JU 22.56", (92.48, 539.29, 125.42, 573.99)),
    ("JUg", "al450", 204, "JU 44.37", (442.77, 209.59, 475.7, 244.29)),
    ("JUd", "al450", 196, "JU 29.52", (302.6, 522.79, 335.54, 557.43)),
    ("JUx", "al450", 188, "JU 16.56", (302.6, 572.17, 335.54, 623.37)),
    ("PUy", "al450", 264, "PU 4.10", (372.68, 382.69, 405.62, 417.39)),
    ("Zhongy", "al116", 603, "Zhong 8.18", (1018, 333, 1109, 428)),
]


def rule(page, box):
    """Find a horizontal rule starting under the selected sign, stopping at a break."""
    x, y, u, v = map(float, box.split(","))
    segs = sorted(
        (r.x0, r.x1, r.y0)
        for t in page.get_drawings()
        if abs((r := t["rect"]).y0 - v) < 0.2 and r.height < 1 and r.x0 >= x - 0.2
    )
    require(segs and abs(segs[0][0] - x) < 0.25, "No underline")
    a, b, h = segs[0]
    count = 1
    if b - a < 2:
        for left, right, yy in segs[1:]:
            if left - b > 1.6 or right - left >= 2 or abs(h - yy) > 0.01:
                break
            b = right
            count += 1
    return a, b, h, count


def lines(pdf):
    z = read(APP / "zhun/zfinal.tsv")
    selected = {"19.21", "30.23", "19.31", "31.13", "35.3", "35.5", "12.38"}
    for k, t in enumerate(z):
        addr = t["line"] + "." + t["place"]
        if addr not in selected:
            continue
        p = pdf[int(t["pdf"]) - 1]
        x1, x2, y, n = rule(p, t["box"])
        span = []
        for s in z[k:]:
            left, top, right, bottom = map(float, s["box"].split(","))
            if abs(bottom - y) > 0.2 or not x1 <= (left + right) / 2 <= x2:
                break
            span.append(s["symbol"])
        yield dict(
            at=addr,
            page=t["pdf"],
            style="solid" if n == 1 else "dash",
            segments=n,
            left=round(x1, 3),
            right=round(x2, 3),
            y=round(y, 3),
            n=len(span),
            symbols=" ".join(span),
            next=z[k + len(span)]["symbol"],
        )


def main():
    books = index(read(CORPUS / "sources.lock.tsv"), "id")
    folder = OUT / "clips"
    folder.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        docs = {}
        boxes = []
        for key, ref, num, at, b in DETAILS:
            if ref not in docs:
                docs[ref] = stack.enter_context(fitz.open(checked(books[ref])))
            page = docs[ref][num - 1]
            require(page.rect.contains(fitz.Rect(b)), key)
            page.get_pixmap(clip=b, matrix=fitz.Matrix(8, 8), colorspace=fitz.csGRAY).save(
                folder / (key + ".png")
            )
            boxes.append(dict(id=key, ref=ref, page=num, at=at, box=",".join(map(str, b))))
        for k, rows in [("lines", list(lines(docs["WuZhun"]))), ("boxes", boxes)]:
            filename = k + ".tsv"
            write(OUT / filename, rows)
            if (BASE / filename).exists():
                require(read(OUT / filename) == read(BASE / filename), "Review " + filename)
            print(k, len(rows))


if __name__ == "__main__":
    main()
