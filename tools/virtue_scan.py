"""Check a Chinese five-virtue parallel against a Khitan collation. No source images are exported."""

from argparse import ArgumentParser
from collections import defaultdict
from contextlib import ExitStack

import pymupdf as fitz
from tiles_scan import HEAD, reader, search, widths

from khitan.core import DATA, LOCAL, index, read, require, write
from khitan.sources import checked, selected

FOLDER = LOCAL / "virtue"
BASE = DATA / "studies/virtue"
NUMERALS = "029 030 368".split()
STEMS = ["247-019-" + n for n in "045 152 153 104 137".split()]
STEMS += ["247-019"]
NEXT = "119 190 019-224-327 019-224-327-131".split()
WORDS = NUMERALS + STEMS + NEXT
PAGES = {
    "al302": [6, 7, 5, 4, 3, 2],
    "al428": [17],
    "al352": [6],
    "al116": [547, 533, 537, 549, 551, 620],
    "al408": [4],
}


def scan():
    sources = index(selected("gather-scan"), "id")
    model = reader(None)
    with ExitStack() as stack:
        for k, pages in PAGES.items():
            doc = stack.enter_context(fitz.open(checked(sources[k])))
            for pg in pages:
                print(k, pg, flush=True)
                for word, ranks in search(doc[pg - 1], model, WORDS, widths(k, pg), limit=96).items():
                    for i, coords in enumerate(ranks, 1):
                        yield dict(zip(HEAD, [k, pg, word, i, *coords], strict=True))


def nearby(u, v):
    # Within the same vertical column and at a plausible distance for the next group.
    x, y, b = map(float, (u["x"], u["y"], u["size"]))
    xx, yy, bb = map(float, (v["x"], v["y"], v["size"]))
    m = (b + bb) / 2
    return abs(xx - x) < 0.97 * m and 0.86 * m < yy - y < 3.95 * m and 0.38 < bb / b < 2.65


def pairs(rows):
    docs = defaultdict(lambda: defaultdict(list))
    for t in rows:
        docs[t["ref"], int(t["page"])][t["word"]].append(t)
    for (k, pg), dd in sorted(docs.items()):
        for family, left, right in [
            ("number", NUMERALS, STEMS),
            ("after", STEMS, NEXT[:2]),
            ("last", NEXT[:2], NEXT[2:]),
        ]:
            choices = []
            for a in left:
                for u in dd[a]:
                    for b in right:
                        for v in dd[b]:
                            if nearby(u, v):
                                choices.append(
                                    (round(float(u["score"]) + float(v["score"]), 4), a, b, u, v)
                                )
            kept = []
            for j, (score, a, b, u, v) in enumerate(sorted(choices, key=lambda r: -r[0]), 1):
                x, y, z = map(float, (u["x"], u["y"], u["size"]))
                if any(abs(x - xx) < 0.8 * z and abs(y - yy) < 0.8 * z for xx, yy in kept):
                    continue
                kept.append((x, y))
                yield dict(
                    ref=k,
                    page=pg,
                    family=family,
                    rank=len(kept),
                    score=score,
                    left=a,
                    n1=u["n"],
                    x=x,
                    y=y,
                    b=z,
                    right=b,
                    n2=v["n"],
                    xx=v["x"],
                    yy=v["y"],
                    bb=v["size"],
                )
                if len(kept) == 24:
                    break


def sheets(rows):
    from PIL import Image, ImageDraw, ImageFont

    locks = index(selected("gather-scan"), "id")
    for fam in ["number", "after", "last"]:
        shown = [r for r in rows if r["ref"] == "al302" and r["family"] == fam]
        with fitz.open(checked(locks["al302"])) as doc:
            for idx in range(0, len(shown), 48):
                group = shown[idx : idx + 48]
                out = Image.new("L", (12 * 94, ((len(group) + 11) // 12) * 149), 231)
                pen = ImageDraw.Draw(out)
                for j, t in enumerate(group):
                    x, y = map(float, (t["x"], t["y"]))
                    pn = int(t["page"])
                    p = doc[pn - 1]
                    pm = p.get_pixmap(
                        matrix=fitz.Matrix(2.1, 2.1),
                        clip=[x - 18, y - 18, x + 18, y + 41],
                        colorspace=fitz.csGRAY,
                    )
                    im = Image.frombytes("L", (pm.width, pm.height), pm.samples)
                    u, v = j % 12 * 94, j // 12 * 149
                    out.paste(im, (u + 6, v + 16))
                    pen.text(
                        (u + 1, v + 2),
                        f"p{pn}.{t['rank']} {x:.0f},{y:.0f}",
                        0,
                        font=ImageFont.load_default(size=11),
                    )
                    pen.line([u, v + 54, u + 6, v + 54], 0, width=2)
                out.save(FOLDER / f"{fam}{idx}.png")


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--reuse", action="store_true", help="Use scan results in local/virtue.")
    cli.add_argument(
        "--sheet", action="store_true", help="Render from the published coordinates, no model needed."
    )
    args = cli.parse_args()
    FOLDER.mkdir(parents=True, exist_ok=True)
    if args.sheet:
        sheets(read(BASE / "pairs.tsv"))
        return
    if not args.reuse:
        write(FOLDER / "scan.tsv", list(scan()))
    rows = read(FOLDER / "scan.tsv")
    result = list(pairs(rows))
    write(FOLDER / "pairs.tsv", result)
    print(len(rows), "candidates,", len(result), "pairs")
    if (BASE / "pairs.tsv").exists():
        require(
            read(FOLDER / "pairs.tsv") == read(BASE / "pairs.tsv"),
            "Pair rankings differ. Compare local/virtue/pairs.tsv.",
        )


if __name__ == "__main__":
    main()
