"""Audit photographed or printed alternatives, with positions fixed before classification."""

from argparse import ArgumentParser
from contextlib import ExitStack

import numpy as np
import pymupdf
from kss_tiles import K, encode, eprob, idx, parts, pool, reader
from PIL import Image, ImageDraw, ImageFont

from khitan.core import LOCAL, index, read, require, write
from khitan.ling import HERE
from khitan.sources import checked, selected

OUT = LOCAL / "studies" / "ling"


def recognize(boxes):
    tokens = []
    thumbs = []
    files = index(selected("ling"), "id")
    with ExitStack() as stack:
        docs = {}
        for v in boxes:
            key = v["ref"]
            if key not in docs:
                docs[key] = stack.enter_context(pymupdf.open(checked(files[key])))
            page = docs[key][int(v["page"]) - 1]
            rect = pymupdf.Rect([float(x) for x in v["rect"].split(",")])
            require(page.rect.contains(rect) and not rect.is_empty, v["id"])
            s = int(v["scale"])
            img = page.get_pixmap(
                clip=rect, matrix=pymupdf.Matrix(s, s), colorspace=pymupdf.csGRAY, alpha=False
            )
            a = np.frombuffer(img.samples, np.uint8).reshape(img.height, img.width)
            thumbs.append(Image.fromarray(a))
            tokens.extend(encode(p) for p in parts(255 - a, 2))
    pred = pool(eprob(reader(), tokens))
    signs = {i: t for t, i in idx.items()}
    result = []
    thumb = Image.new("L", (4 * 196, ((len(boxes) + 3) // 4) * 137), 238)
    draw = ImageDraw.Draw(thumb)
    font = ImageFont.load_default(size=14)
    for i, r in enumerate(boxes):
        pair = pred[2 * i : 2 * i + 2, :K]
        order = np.argsort(-pair, axis=1, kind="stable")
        ref = r["printed"].split("-")
        best = "-".join(signs[int(q[0])] for q in order)
        result.append(
            dict(
                id=r["id"],
                predicted=best,
                rank1=int(np.flatnonzero(order[0] == idx[ref[0]])[0] + 1),
                rank2=int(np.flatnonzero(order[1] == idx[ref[1]])[0] + 1),
                first_pair="/".join(signs[int(j)] for j in order[0, :3]),
                last_pair="/".join(signs[int(j)] for j in order[1, :3]),
            )
        )
        x, y = (i % 4) * 196, (i // 4) * 137
        draw.text((x + 6, y + 3), r["id"] + "  " + r["printed"], font=font, fill=12)
        im = thumbs[i]
        im.thumbnail((180, 90))
        thumb.paste(im, (x + (196 - im.width) // 2, y + 21 + (90 - im.height) // 2))
        draw.text((x + 6, y + 113), "top  " + best, font=font, fill=16)
    return result, thumb


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument(
        "--new-run",
        action="store_true",
        help="Keep new results locally and skip comparison with the frozen run.",
    )
    a = p.parse_args()
    counts, thumb = recognize(read(HERE / "endings.tsv"))
    dest = OUT / "rank.tsv"
    write(dest, counts)
    thumb.save(OUT / "endings.png")
    print(
        sum(t["rank1"] == 1 for t in counts),
        sum(t["rank2"] == 1 for t in counts),
        sum(t["rank1"] == t["rank2"] == 1 for t in counts),
        "out of",
        len(counts),
    )
    if not a.new_run:
        require(read(dest) == read(HERE / "rank.tsv"), "Different predictions. See local rank.tsv.")


if __name__ == "__main__":
    main()
