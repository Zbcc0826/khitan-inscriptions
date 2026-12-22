"""Evaluate raw brightness parameters on other lines, without fitting to the two readings."""

import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from affairs_blanks import witness

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from khitan.core import APP, DATA, LOCAL, read, require, write
from khitan.spacing import inprint


def measure(img, rows, holdout):
    values = np.asarray(img)
    bins = defaultdict(list)
    for t in read(DATA / "studies/affairs/blanks.tsv"):
        bins[tuple(int(t[k]) for k in ["level", "width", "shift", "minimum"])].append(t)
    bank = list(inprint(rows))
    locations = {t["addr"]: i for i, t in enumerate(rows)}
    p = [locations[t["after"]] for t in bank]
    y = np.array([round(float(rows[i]["y"])) for i in p])
    h = np.array([round(float(rows[i + 1]["y"])) for i in p]) - y
    x = np.array([round((float(rows[i]["x"]) + float(rows[i + 1]["x"])) / 2) for i in p])
    w = np.array([bool(t["wide"]) for t in bank])
    lim = np.arange(h.max())
    on = lim[None, :] < h[:, None]
    yy = np.minimum(y[:, None] + lim[None, :], values.shape[0] - 1)
    lines = np.array([int(r["line"]) for r in bank])
    within = sorted(set(lines[w]) & set(lines[~w]))
    cache = {}
    for (threshold, width, shift, minimum), (first, second) in bins.items():
        key = (width, shift)
        if key not in cache:
            # The nth brightest pixel is below threshold iff fewer than n pixels pass.
            raw = values[yy[:, :, None], x[:, None, None] + shift + np.arange(-width // 2, width // 2)]
            cache[key] = np.sort(raw, axis=-1)[:, :, -4:].copy()
        low = (cache[key][:, :, -minimum] < threshold) & on
        reset = np.maximum.accumulate(np.where(low, -1, lim), axis=1)
        longest = (lim - reset).max(axis=1)
        a, b = longest[w], longest[~w]
        diff = a[:, None] - b[None, :]
        counts = 2 * (diff > 0).astype("int32") + (diff == 0)
        pair2 = int(counts.sum())
        # Omit all comparisons in which either member belongs to a held-out line.
        col = counts.sum(0)
        row = counts.sum(1)
        for line in within:
            aw, bw = lines[w] == line, lines[~w] == line
            testing = counts[aw][:, bw]
            train = pair2 - int(col[bw].sum() + row[aw].sum() - testing.sum())
            holdout[line].append(
                dict(
                    line=line,
                    level=threshold,
                    width=width,
                    shift=shift,
                    minimum=minimum,
                    train2=train,
                    train_pairs=int((~aw).sum() * (~bw).sum()),
                    test2=int(testing.sum()),
                    test_pairs=testing.size,
                    best19=first["best"],
                    best30=second["best"],
                )
            )
        yield dict(
            level=threshold,
            width=width,
            shift=shift,
            minimum=minimum,
            wide=len(a),
            tight=len(b),
            twice_correct=pair2,
            order=round(pair2 / (2 * diff.size), 7),
            best19=first["best"],
            best30=second["best"],
            score19=first["three"],
            score30=second["four"],
        )


if __name__ == "__main__":
    folds = defaultdict(list)
    results = sorted(
        measure(witness(), read(APP / "zhun/zchosen.tsv"), folds), key=lambda t: -t["twice_correct"]
    )
    held = []
    for line, block in sorted(folds.items()):
        best = max(t["train2"] for t in block)
        ties = [t for t in block if t["train2"] == best]
        held.append(dict(**ties[0], ties=len(ties)))
    for key, rows in [("stability", results), ("held", held)]:
        output = LOCAL / ("affairs/" + key + ".tsv")
        output.parent.mkdir(parents=True, exist_ok=True)
        write(output, rows)
        base = DATA / ("studies/affairs/" + key + ".tsv")
        if base.exists():
            require(read(output) == read(base), "Check stability test")
        print(key, len(rows))
