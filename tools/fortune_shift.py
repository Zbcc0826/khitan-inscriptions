"""Post-hoc robustness grid. Keep the original crop fixed as the published primary test."""

from itertools import product

import pymupdf as fitz
from fortune_stone import (
    BASE,
    OUT,
    D,
    checked,
    index,
    match,
    pixels,
    predict,
    read,
    reader,
    require,
    selected,
    write,
)


def checks(rows, doc):
    model = reader()
    for dx, dy in product((-1, -0.5, 0, 0.5, 1), repeat=2):
        shift = [dx, dy] * 2
        adj = [
            dict(
                r,
                rubbing=",".join(
                    str(float(x) + delta) for x, delta in zip(r["rubbing"].split(","), shift)
                ),
            )
            for r in rows
        ]
        ims = {(r["id"], kind): pixels(doc, r, kind) for r in adj for kind in ("rubbing", "print")}
        ranks = {
            r["id"]: r for r in predict(adj, ims, model) if r["layer"] == "rubbing" and r["slot"] == 4
        }
        sums = [round(sum(t["corr"] for t in q), 6) for q in group(list(match(ims)))]
        out = dict(dx=dx, dy=dy)
        for k in D:
            out[k] = ranks[k]["rank348"] - ranks[k]["rank020"]
        out["hit"] = sum((out[k] > 0) == (ranks[k]["expected"] == "020") for k in D)
        out.update(same=sums[0], cross=sums[1], other=sums[2], wins=int(sums[0] > max(sums[1:])))
        yield out


def group(seq):
    for k in [1, 2, 3]:
        yield [r for r in seq if r["pairing"] == k]


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    rows = [r for r in read(BASE / "boxes.tsv") if r["id"] in D]
    with fitz.open(checked(index(selected("gather-scan"), "id")["al272"])) as doc:
        result = list(checks(rows, doc))
    name = "shift.tsv"
    write(OUT / name, result)
    print(
        "All four right:",
        sum(t["hit"] == 4 for t in result),
        "Best pairing:",
        sum(t["wins"] for t in result),
    )
    if (BASE / name).exists():
        require(read(OUT / name) == read(BASE / name), "Inspect shift.tsv")


if __name__ == "__main__":
    main()
