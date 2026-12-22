"""An exploratory lateral-ink check. The strip was chosen after inspecting examples."""

import sys
from contextlib import ExitStack
from pathlib import Path

import cv2
import numpy as np
import pymupdf as fitz

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from block_daw import identity, picture
from block_net import BASE, OUT, measure, primary, test_inputs

from khitan.core import index, read, require, write
from khitan.sources import checked, selected


def area(page, r):
    x, y, b = map(float, (r["x"], r["y"], r["size"]))
    q = page.get_pixmap(
        clip=fitz.Rect(x - 2 * b, y - 2 * b, x + 2 * b, y + 2 * b),
        matrix=fitz.Matrix(32 / b, 32 / b),
        colorspace=fitz.csGRAY,
    )
    a = np.full((129, 129), 255, np.uint8)
    m = np.frombuffer(q.samples, np.uint8).reshape(q.height, q.width)
    xo = int(q.x - round(x * 32 / b)) + 64
    yo = int(q.y - round(y * 32 / b)) + 64
    a[max(0, yo) : min(yo + q.height, 129), max(0, xo) : min(xo + q.width, 129)] = m[
        max(0, -yo) : min(129 - yo, q.height), max(0, -xo) : min(129 - xo, q.width)
    ]
    return a


def side(a):
    t = cv2.threshold(a, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1] / 255
    u = t[53:76]
    return round(float(max(u[:, 81:106].mean(), u[:, 23:48].mean())), 5)


def hold():
    gold, rr, _ = test_inputs("test")
    saved = read(BASE / "test.tsv")
    with fitz.open(primary()) as book:
        for t, k in zip(rr, saved, strict=True):
            require(
                (t["doc"], t["page"], t["word"], t["n"]) == (k["doc"], k["pg"], k["word"], k["n"]),
                "Check rank order",
            )
            t["ink"] = side(area(book[int(t["page"]) - 1], t))
            t["new"] = k["new"]
    rows = [dict(doc=r["doc"], pg=r["page"], word=r["word"], n=r["n"], ink=r["ink"]) for r in rr]
    write(OUT / "lateral.tsv", rows)
    if (BASE / "lateral.tsv").exists():
        require(read(OUT / "lateral.tsv") == read(BASE / "lateral.tsv"), "Check lateral readings")
    out = []
    for v in ("score", "new"):
        for penalty in (0, 12):
            table = [dict(t, combined=round(float(t[v]) - penalty * t["ink"], 5)) for t in rr]
            out.append(dict(appearance=v, penalty=penalty, **measure(table, gold)))
    write(OUT / "sides.tsv", out)
    if (BASE / "sides.tsv").exists():
        require(read(OUT / "sides.tsv") == read(BASE / "sides.tsv"), "Check lateral score totals")
    return out


def cross(daw):
    # Score all possible entrants into the first forty in either list. Outside
    # this set even zero penalty cannot reach the last reported score.
    hi = 0.60
    cand = sorted(
        [r for r in daw if float(r["score"]) >= hi or float(r["combined"]) >= hi], key=identity
    )
    require(len(daw) == 8050 and len({identity(r) for r in daw}) == 8050, "Run block_daw first")
    locks = index(selected("gather-scan"), "id")
    with ExitStack() as stack:
        docs = {}
        for r in cand:
            k = r["ref"]
            if k not in docs:
                docs[k] = stack.enter_context(fitz.open(checked(locks[k])))
            pg = docs[k][int(r["page"]) - 1]
            v = side(area(pg, r))
            r["ink"] = v
            for key in ("score", "combined"):
                r[key + "_side"] = round(float(r[key]) - 12 * v, 5)
    field = [
        {
            key: r.get(key, "")
            for key in "before after ref page n score x y size logit combined ink".split()
        }
        for r in daw
    ]
    write(OUT / "field.tsv", field)
    if (BASE / "field.tsv").exists():
        require(read(OUT / "field.tsv") == read(BASE / "field.tsv"), "Check cross-document table")
    result = []
    for key in ["combined_side", "score_side"]:
        order = sorted(cand, key=lambda r: (-r[key], *identity(r)))
        require(order[39][key] > hi, "A lower gate is needed")
        for i, r in enumerate(order[:40], 1):
            result.append(dict(rule=key, position=i, **r))
    return result


if __name__ == "__main__":
    print(hold(), flush=True)
    entries = cross(read(OUT / "daw.tsv"))
    write(OUT / "ink.tsv", entries)
    if (BASE / "ink.tsv").exists():
        require(read(OUT / "ink.tsv") == read(BASE / "ink.tsv"), "Different lateral search result")
    picture([dict(t, after=t["position"]) for t in entries[:40]], 900)
