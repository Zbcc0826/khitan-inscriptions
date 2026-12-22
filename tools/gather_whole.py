"""Compare whole crops against all legible al116 windows. No synthetic font or sign count filter."""

import sys
from collections import defaultdict
from contextlib import ExitStack
from itertools import product
from pathlib import Path

import cv2
import numpy as np
import pymupdf
from nu_check import features, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from khitan.core import LOCAL, index, read, require, write
from khitan.database import load_layer
from khitan.gather import HERE
from khitan.sources import checked, selected


def library(doc):
    by = defaultdict(list)
    for r in load_layer("extended"):
        if r["ok"] != "1" or not r["box"]:
            continue
        p, x, y, u, v = map(int, r["box"].split(","))
        by[p].append((r["num"], f"{r['doc']} {r['edition']}.{r['slot']}", x, y, u, v))
    windows = []
    for p in sorted(by):
        px = doc[p - 1].get_pixmap(colorspace=pymupdf.csGRAY)
        a = 255 - np.frombuffer(px.samples, np.uint8).reshape(px.height, px.width)
        for code, point, x, y, u, v in by[p]:
            b = a[y:v, x:u]
            # Recorded boxes are already closely cut. Apply the same aspect transform as patch().
            x0, y0, w, h = cv2.boundingRect((b >= 80).astype(np.uint8))
            require(min(w, h) > 0, point)
            b = b[y0 : y0 + h, x0 : x0 + w]
            sy, sx = [min(54, max(1, round(54 * (e / max(w, h)) ** 0.68))) for e in (h, w)]
            X, Y = (64 - sx) // 2, (64 - sy) // 2
            obj = np.zeros((64, 64), np.uint8)
            obj[Y : Y + sy, X : X + sx] = cv2.resize(
                b, (sx, sy), interpolation=cv2.INTER_AREA if max(h, w) > 54 else cv2.INTER_CUBIC
            )
            windows.append((p, code, point, obj))
    return windows


def run():
    pieces = read(HERE / "pieces.tsv")
    locks = index(selected("gather"), "id")
    with ExitStack() as stack:
        docs = {
            n: stack.enter_context(pymupdf.open(checked(locks[n]))) for n in {i["ref"] for i in pieces}
        }
        ref = library(docs["al116"])
        print(len(ref), "reference windows")
        templates = features([r[-1] for r in ref])
        codes = np.array([r[1] for r in ref])
        pages = np.array([r[0] for r in ref])
        out = []
        for r in pieces:
            a, b, c, d = map(float, r["rect"].split(","))
            doc = docs[r["ref"]]
            p = int(r["page"])
            q = features(
                [
                    patch(doc[p - 1], (a + dx, b + dy, c + dx, d + dy))
                    for dx, dy in product((-0.6, 0, 0.6), repeat=2)
                ]
            )
            s = sum(0.5 * i @ j.T for i, j in zip(q, templates))
            m = pages != p if r["ref"] == "al116" else np.ones(len(ref), bool)
            avg = s.mean(0)
            # Give each type its best exemplar. Also report reference coverage and nearest witness.
            order = [i for i in (-avg).argsort(kind="stable") if m[i]]
            ranked = list(dict.fromkeys(codes[order]))

            def rank(code):
                return ranked.index(code) + 1 if code in ranked else ""

            def n(code):
                return int(((codes == code) & m).sum())

            # Exploratory challenge: avoid giving the 21 H samples 21 chances vs. the one X.
            # Compare each H to every attested spelling with the full -327-073 ending.
            h = avg[m & (codes == "340-127")]
            x = avg[m & np.char.endswith(codes, "-327-073")]
            wins = int((h[:, None] > x).sum())
            ties = int((h[:, None] == x).sum())
            exact = avg[m & (codes == "340-327-073")]
            top = order[0]
            rank0 = rank(r["code"])
            out.append(
                dict(
                    id=r["id"],
                    query=r["code"],
                    seen=n(r["code"]),
                    rank=rank0,
                    first=codes[top],
                    where=ref[top][2],
                    second=ranked[1],
                    third=ranked[2],
                    wins=int((codes[m][s[:, m].argmax(1)] == r["code"]).sum()) if rank0 else "",
                    types=len(ranked),
                    windows=len(order),
                    H_rank=rank("340-127"),
                    H_n=n("340-127"),
                    X_rank=rank("340-327-073"),
                    X_n=n("340-327-073"),
                    ext_n=len(x),
                    H_better=wins,
                    ties=ties,
                    total=len(h) * len(x),
                    H_vs_X=int((h[:, None] > exact).sum()) if len(exact) else "",
                    best_ext=next(v for v in ranked if v.endswith("-327-073")),
                    ext_rank=next(i + 1 for i, v in enumerate(ranked) if v.endswith("-327-073")),
                )
            )
    return out


if __name__ == "__main__":
    values = run()
    dest = LOCAL / "gather" / "whole.tsv"
    write(dest, values)
    for v in values:
        print(v["id"], v["query"], v["rank"], v["first"], v["where"], v["H_rank"], v["X_rank"])
    require(read(dest) == read(HERE / "whole.tsv"), "compare local/gather/whole.tsv to public ranks")
