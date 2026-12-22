"""Compare the glyphs in the rubbing with the printed transcription. All visual output is local."""

from argparse import ArgumentParser
from itertools import combinations

import cv2
import numpy as np
import pymupdf as fitz
from kss_tiles import IDS, K, encode, eprob, idx, parts, pool, reader
from PIL import Image, ImageDraw, ImageFont

from khitan.core import DATA, LOCAL, index, read, require, write
from khitan.sources import checked, selected

BASE = DATA / "studies/fortune"
OUT = LOCAL / "fortune"
D = ("W30", "W31", "D", "W33")


def pixels(doc, row, kind):
    stone = kind == "rubbing"
    p = 17 if stone else int(row["print_page"])
    box = list(map(float, row["rubbing" if stone else "print_box"].split(",")))
    zoom = 5
    pic = doc[p - 1].get_pixmap(matrix=fitz.Matrix(zoom, zoom), clip=box, colorspace=fitz.csGRAY)
    a = np.frombuffer(pic.samples, np.uint8).reshape(pic.height, pic.width)
    return a if stone else 255 - a


def compare(x, y):
    # Contrast-normalize the overlap only. At most 1/8 of the width on either axis.
    def normalize(a):
        h, w = a.shape
        return cv2.resize(a[h // 2 :, w // 2 :], (40, 40), interpolation=cv2.INTER_AREA).astype(
            np.float64
        )

    x, y = normalize(x), normalize(y)

    def corr(p, q):
        p, q = p - p.mean(), q - q.mean()
        return (p * q).sum() / np.sqrt((p * p).sum() * (q * q).sum())

    best = (-2, 0, 0)
    for dx in range(-5, 6):
        for dy in range(-5, 6):
            l, r = max(0, dx), min(40, 40 + dx)
            u, b = max(0, dy), min(40, 40 + dy)
            s = corr(x[u:b, l:r], y[u - dy : b - dy, l - dx : r - dx])
            if s > best[0]:
                best = (s, dx, dy)
    return (round(best[0], 6), best[1], best[2])


def match(images):
    for a, b in combinations(D, 2):
        s, dx, dy = compare(images[a, "rubbing"], images[b, "rubbing"])
        group = (
            1
            if (a, b) in [("W30", "W31"), ("D", "W33")]
            else 2
            if (a, b) in [("W30", "D"), ("W31", "W33")]
            else 3
        )
        yield dict(a=a, b=b, pairing=group, corr=s, dx=dx, dy=dy)


def predict(rows, images, model):
    labels = []
    ims = []
    for row in rows:
        signs = row["signs"].split("-")
        for kind in ["rubbing", "print"]:
            source = images[row["id"], kind]
            for i, a in enumerate(parts(source, len(signs))):
                labels.append((row["id"], kind, i + 1, signs[i]))
                ims.append(encode(a))
    for (name, kind, i, ref), values in zip(labels, pool(eprob(model, ims))[:, :K], strict=True):
        order = np.argsort(-values, kind="stable")
        ranks = np.argsort(order) + 1
        yield dict(
            id=name,
            layer=kind,
            slot=i,
            expected=ref,
            rank=int(ranks[idx[ref]]),
            top=IDS[int(order[0])],
            next=IDS[int(order[1])],
            rank020=int(ranks[idx["020"]]),
            rank348=int(ranks[idx["348"]]),
        )


def sheet(rows, images):
    im = Image.new("L", (186 * len(rows), 620), 242)
    draw = ImageDraw.Draw(im)
    font = ImageFont.load_default(size=21)
    for j, r in enumerate(rows):
        x = j * 186 + 7
        draw.text((x, 8), r["id"], 13, font=font)
        for i, kind in enumerate(["rubbing", "print"]):
            a = images[r["id"], kind]
            p = Image.fromarray(a if not i else 255 - a)
            h = min(260, round(p.height * 164 / p.width))
            w = round(p.width * h / p.height)
            im.paste(p.resize((w, h)), (x + (164 - w) // 2, 44 + i * 282 + (260 - h) // 2))
    im.save(OUT / "stone.png")


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--sheet", action="store_true")
    args = cli.parse_args()
    rows = read(BASE / "boxes.tsv")
    OUT.mkdir(exist_ok=True, parents=True)
    with fitz.open(checked(index(selected("gather-scan"), "id")["al272"])) as doc:
        images = {(r["id"], k): pixels(doc, r, k) for r in rows for k in ("rubbing", "print")}
    if args.sheet:
        sheet(rows, images)
    checks = {"stone": list(predict(rows, images, reader())), "matches": list(match(images))}
    for k, t in checks.items():
        name = k + ".tsv"
        write(OUT / name, t)
        print(name, len(t))
        if (BASE / name).exists():
            require(read(OUT / name) == read(BASE / name), "Check your results for " + name)


if __name__ == "__main__":
    main()
