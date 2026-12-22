"""Check final-sign errors with known block sizes. Keep glyph IDs and readings separate."""

from collections import Counter, defaultdict
from itertools import product

import numpy as np
import pymupdf as fitz
from kss_tiles import IDS, K, encode, eprob, held, pagearr, parts, pool, reader

from khitan.core import DATA, LOCAL, SOURCES, index, read, require, write
from khitan.database import load_layer
from khitan.sources import checked, selected

BASE = DATA / "studies/affairs"
OUT = LOCAL / "affairs"
WATCH = ("269", "341", "252", "311", "107", "347")
SHIFTS = (-1, -0.5, 0, 0.5, 1)
# The three Nu20 controls are plausible identifications, not ground truth.
OTHER = [
    ("ill", "269,116,285,135", 4),
    ("die", "270,138,285,157", 3),
    ("age", "271,207,286,231", 3),
]


def predict(model, patches):
    mat = pool(eprob(model, patches))[:, :K]
    return [[IDS[int(i)] for i in ids] for ids in np.argsort(-mat, kind="stable")[:, :5]]


def score(row, trials):
    mid = trials[len(trials) // 2]
    c = Counter(t[0] for t in trials)
    return dict(
        **row,
        top=mid[0],
        first5=" ".join(mid),
        shifts=len(trials),
        **{"top" + x: c[x] for x in WATCH},
        other=sum(n for k, n in c.items() if k not in WATCH),
    )


def controls(model, source):
    hold = read(DATA / "studies/tiles/hold.tsv")
    ranks = {(r["doc"], r["line"], r["slot"]): r["ranks"].split(",")[-1] for r in hold}
    pages = defaultdict(list)
    for r in load_layer("extended"):
        if r["ok"] == "1" and r["box"] and r["doc"] in held:
            pages[int(r["box"].split(",")[0])].append(r)
    seen = set()
    with fitz.open(checked(source["al116"], SOURCES)) as doc:
        for p, rows in sorted(pages.items()):
            a = pagearr(doc[p - 1], 1)
            labels, patches = [], []
            for r in rows:
                key = r["doc"], r["line"], r["slot"]
                seen.add(key)
                seq = r["num"].split("-")
                n, last = len(seq), seq[-1]
                _, x, y, u, v = map(int, r["box"].split(","))
                start = len(patches)
                for dx, dy in product(SHIFTS, repeat=2):
                    i, j = round((u - x) * dx / 20), round((v - y) * dy / 20)
                    box = a[y + j : v + j, x + i : u + i]
                    require(box.shape == (v - y, u - x), "Clipped control")
                    patches.append(encode(list(parts(box, n))[-1]))
                label = dict(
                    at=f"{key[0]} {key[1]}.{key[2]}",
                    length=n,
                    reference=last if last in WATCH else "other",
                )
                labels.append((key, label, last, slice(start, len(patches))))
            preds = predict(model, patches)
            for key, label, last, sl in labels:
                row = score(label, preds[sl])
                require((row["top"] == last) == (ranks[key] == "1"), f"Rank changed at {key}")
                yield row
    require(len(seen) == len(hold) and seen == set(ranks), "Changed control set")


def nu(model, source):
    cases = index(read(BASE / "cuts.tsv"), "id")
    boxes = [(t, cases[t]["box"], 4) for t in ("Nu", "Nu24")] + OTHER
    with fitz.open(checked(source["al408"])) as doc:
        page = doc[3]
        for name, box, length in boxes:
            patches = []
            rect = list(map(float, box.split(",")))
            for dx, dy in product(SHIFTS, repeat=2):
                clip = [v + t for v, t in zip(rect, [dx, dy] * 2, strict=True)]
                pix = page.get_pixmap(clip=clip, matrix=fitz.Matrix(6, 6), colorspace=fitz.csGRAY)
                a = 255 - np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width)
                patches.append(encode(list(parts(a, length))[-1]))
            label = dict(id=name, ref="al408", page=4, box=box, length=length)
            yield score(label, predict(model, patches))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    model = reader()
    source = index(selected("gather-scan"), "id")
    for name, method in [("er_nu", nu), ("er_hold", controls)]:
        data = list(method(model, source))
        file = name + ".tsv"
        write(OUT / file, data)
        if (BASE / file).is_file():
            require(read(OUT / file) == read(BASE / file), "Check " + file)
        print(file, len(data), flush=True)
