"""Read the fixed witness windows on local PDFs. No download, no replacement of a source reading."""

import sys
from argparse import ArgumentParser
from contextlib import ExitStack
from itertools import product
from pathlib import Path

import cv2
import numpy as np
import pymupdf as pdf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from khitan.core import CORPUS, LOCAL, SOURCES, index, read, require, write
from khitan.database import load_layer
from khitan.nu import HERE
from khitan.sources import checked

cv2.setNumThreads(1)
OUT = LOCAL / "studies" / "nu"


def patch(page, rect):
    x0, y0, x1, y1 = rect
    r = pdf.Rect(x0, y0, x1, y1)
    require(not r.is_empty and page.rect.contains(r), "outside this edition")
    px = page.get_pixmap(clip=r, matrix=pdf.Matrix(12, 12), colorspace=pdf.csGRAY)
    a = 255 - np.frombuffer(px.samples, dtype="uint8").reshape(px.height, px.width)
    box = cv2.findNonZero((a >= 80).astype("uint8"))
    require(box is not None, "no visible ink")
    x, y, w, h = cv2.boundingRect(box)
    a = a[y : y + h, x : x + w]
    hy, wx = [min(54, max(1, round(54 * (v / max(h, w)) ** 0.68))) for v in (h, w)]
    yy, xx = (64 - hy) // 2, (64 - wx) // 2
    result = np.zeros((64, 64), np.uint8)
    result[yy : yy + hy, xx : xx + wx] = cv2.resize(
        a, (wx, hy), interpolation=cv2.INTER_AREA if max(h, w) > 54 else cv2.INTER_CUBIC
    )
    return result


def features(items):
    def unit(a):
        a = a.astype(np.float32)
        return a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-6)

    hog = cv2.HOGDescriptor((64, 64), (16, 16), (8, 8), (8, 8), 9)
    return (
        unit(
            np.stack(
                [
                    cv2.resize(
                        cv2.GaussianBlur(a, (7, 7), 1.52), (24, 24), interpolation=cv2.INTER_AREA
                    )
                    .ravel()
                    .astype("float32")
                    - a.mean()
                    for a in items
                ]
            )
        ),
        unit(np.stack([hog.compute(a).ravel() for a in items])),
    )


def dump(name, rows):
    write(OUT / (name + ".tsv"), rows)
    truth = HERE / (name + ".tsv")
    if not truth.exists():
        raise ValueError(f"missing reference {truth}")
    return read(OUT / (name + ".tsv")) == read(truth)


def find(docs):
    windows = read(HERE / "windows.tsv")
    count = sum(r["role"] == "row" for r in windows)
    require(count == 19 and all(r["role"] == "row" for r in windows[:count]), "positions changed")
    vectors = []
    for dx, dy in product((-1, -0.5, 0, 0.5, 1), repeat=2):
        patches = []
        for w in windows:
            x, y, u, v = map(float, w["rect"].split(","))
            patches.append(patch(docs[w["ref"]][int(w["page"]) - 1], (x + dx, y + dy, u + dx, v + dy)))
        if dx == dy == 0:
            from PIL import Image, ImageDraw

            img = Image.new("L", (5 * 132, 7 * 142), 240)
            draw = ImageDraw.Draw(img)
            for i, (window, cropped) in enumerate(zip(windows, patches)):
                x0 = (i % 5) * 132 + 2
                y0 = (i // 5) * 142 + 2
                img.paste(Image.fromarray(255 - cropped).resize((120, 120)), (x0, y0))
                draw.text((x0 + 5, y0 + 120), window["id"], fill=8)
            OUT.mkdir(parents=True, exist_ok=True)
            img.save(OUT / "windows.png")
        vectors.append(np.hstack(features(patches)) / 2**0.5)
    a = np.stack(vectors)
    # Each shift on a query is compared with every shift of the row as a whole.
    sims = np.einsum("axk,byk->abxy", a[:, count:], a[:, :count], optimize=True)
    deps = []
    for j, z in enumerate(windows[count:]):
        expected = int(z["compare"]) - 1
        ss = sims[:, :, j]
        raw = ss[12, 12]
        top, runner = (-raw).argsort()[:2]
        deps.append(
            dict(
                id=z["id"],
                compare=expected + 1,
                top=int(top + 1),
                score=f"{raw[top]:.4f}",
                runner=int(runner + 1),
                second=f"{raw[runner]:.4f}",
                rank=int(list((-raw).argsort()).index(expected) + 1),
                wins=int(np.sum(ss.argmax(2) == expected)),
                tries=ss.shape[0] * ss.shape[1],
            )
        )
    return deps


def font_test(docs):
    """Closed inventory, font samples only. Requires the training inputs of kss_train."""
    from kss_train import idx, mkfonts

    fonts = [features(u) for u in mkfonts()]
    signs = {j: k for k, j in idx.items()}
    require(len(signs) == 470, "source alphabet")
    choices = sorted(
        {r["num"] for r in load_layer("extended") if r["ok"] == "1" and r["num"].count("-") == 1}
    )
    rows = []
    for entry in read(HERE / "halves.tsv"):
        p = docs[entry["ref"]][int(entry["page"]) - 1]
        x, y, u, v = map(float, entry["rect"].split(","))
        split = float(entry["split"])
        allscores = []
        for dx, dy, ds in product((-0.6, 0, 0.6), (-0.6, 0, 0.6), (-0.5, 0, 0.5)):
            q = features(
                [
                    patch(p, r)
                    for r in (
                        (x + dx, y + dy, split + ds, v + dy),
                        (split + ds, y + dy, u + dx, v + dy),
                    )
                ]
            )
            z = np.stack([sum(0.5 * a @ b.T for a, b in zip(q, g)) for g in fonts])
            allscores.append(0.81 * z.max(0) + 0.19 * z.mean(0))
        s = np.mean(allscores, axis=0)
        ranking = sorted(choices, key=lambda w: -sum(s[i, idx[c]] for i, c in enumerate(w.split("-"))))
        xrank, yrank = [list((-t).argsort()) for t in s]
        rows.append(
            dict(
                id=entry["id"],
                pairs=len(choices),
                first=ranking[0],
                second=ranking[1],
                third=ranking[2],
                rank_M=ranking.index("133-018") + 1,
                left=signs[xrank[0]],
                left_133=xrank.index(idx["133"]) + 1,
                right=signs[yrank[0]],
                right_018=yrank.index(idx["018"]) + 1,
            )
        )
    return rows


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument(
        "--fonts",
        action="store_true",
        help="also reproduce the four-style comparison on the frozen vocabulary",
    )
    opts = ap.parse_args()
    files = index(read(CORPUS / "sources.lock.tsv"), "id")
    with ExitStack() as stack:
        docs = {
            r: stack.enter_context(pdf.open(checked(files[r], SOURCES)))
            for r in sorted({w["ref"] for w in read(HERE / "windows.tsv")})
        }
        rows = find(docs)
        for r in rows:
            print(
                r["id"],
                "best",
                r["top"],
                "target rank",
                r["rank"],
                "stable",
                r["wins"],
                "/",
                r["tries"],
            )
        agree = dump("within", rows)
        if opts.fonts:
            rows = font_test(docs)
            for r in rows:
                print(r["id"], "font rank", r["rank_M"], r["first"])
            agree = dump("font_scores", rows) and agree
        print("See local/studies/nu/. Check the images. These are shape comparisons only.")
        require(agree, "different numerical results, compare the generated and published tables")
