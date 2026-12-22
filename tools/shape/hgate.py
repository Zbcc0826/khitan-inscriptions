"""Use agreement across three donor fonts and a Han-only best/runner-up gap filter.

This is selective retrieval, not a test of calibrated semantic probabilities.
"""

import re
from collections import defaultdict

import numpy as np
from hanbench import G, feat, fontks, read, unit
from hanc import ROOT, D, R
from hanlarge import bigrows
from hanlex import trad
from hantrain import embed, load, render
from hloan import loans
from hmap import writeout


def calibrate(styles):
    """Match each Han glyph to two other styles, masking its own code point."""
    gaps = []
    for j, u in enumerate(styles):
        v = unit(np.delete(styles, j, axis=0).mean(0))
        available = (np.linalg.norm(u, axis=1) > 0.01) & (np.linalg.norm(v, axis=1) > 0.01)
        scores = u @ v.T
        np.fill_diagonal(scores, -np.inf)
        top = np.partition(scores, -2, axis=1)
        gaps.extend((top[:, -1] - top[:, -2])[available].tolist())
    return len(gaps), float(np.quantile(gaps, 0.95))


def evaluate(task, ids, v, labels, zh, zz, styles, threshold):
    scores = v @ zz.T
    each = np.stack([(v @ u.T).argmax(1) for u in styles])
    order = np.argsort(-scores, axis=1, kind="stable")
    rank1 = order[:, 0]
    value = scores[np.arange(len(v)), rank1]
    delta = value - scores[np.arange(len(v)), order[:, 1]]
    yes = np.all(each == rank1[None, :], axis=0)
    high = yes & (delta >= threshold)
    for j, w in enumerate(ids):
        gold = labels.get(w, ())
        hit = str(int(zh[rank1[j]] in gold)) if gold else "-"
        yield dict(
            task=task,
            number=w,
            answers=len(gold),
            match=hit,
            top=zh[rank1[j]],
            styles="".join(zh[x] for x in each[:, j]),
            score=round(float(value[j]), 6),
            margin=round(float(delta[j]), 6),
            same=int(yes[j]),
            strong=int(high[j]),
            first3="".join(zh[x] for x in order[j, :3]),
        )


def syllables(zh, net):
    # Ōtake's regular three-digit forms only. Join by the original numbering, not by index position.
    cp = {r["CWJ"]: r["U"].removeprefix("U+") for r in read(ROOT / "data/corpus/codepoints.tsv")}
    counts = defaultdict(set)
    for row in read(R / "m_data_otake2020_loan_spellings.tsv"):
        source = trad(row["hanzi"])
        sp = row["spelling"]
        if len(source) != 1 or source not in zh or not re.fullmatch(r"[0-9]{3}( [0-9]{3})*", sp):
            continue
        for part in sp.split():
            if part not in cp:
                continue
            counts["single" if " " not in sp else "within", part].add(source)
    ids = sorted({t for k, t in counts})
    chars = [chr(int(cp[t], 16)) for t in ids]
    all_img = np.stack([render(R / f, chars) for f in fontks("S")])
    assert all_img.max((2, 3)).min() > 0
    vecs = unit(np.stack([embed(net, im) for im in all_img]).mean(0))
    for k in ["single", "within"]:
        use = [i for i, t in enumerate(ids) if counts.get((k, t))]
        yield k, [ids[i] for i in use], vecs[use], {ids[i]: counts[k, ids[i]] for i in use}


def banks(zh, net):
    bank = loans(zh)
    cp = [chr(int(x[0][0], 16)) for x in bank.values()]
    raw = render(R / "bslg.ttf", cp)
    assert (raw.max((1, 2)) > 0).all()
    yield "loan", list(bank), unit(embed(net, raw)), {a: g[1] for a, g in bank.items()}
    for task in "LS":
        lab, y = G[task]
        a, b, v = feat(task)
        assert zh == a
        yield task, lab, v, dict(zip(lab, y, strict=True))
    yield from syllables(zh, net)
    b = dict(np.load(D / "big.npz"))
    by = defaultdict(list)
    for ix, r in enumerate(bigrows()):
        if r["grade"] == "E":
            by[r["old"]].append(ix)
    tags = sorted(by, key=int)
    assert len(tags) == 400
    for x in ("pt", "ink"):
        v = unit(np.stack([b[x][by[tag]].mean(0) for tag in tags]))
        yield x, tags, v, {}


def run():
    styles = np.load(D / "hv.npz")["zv"]
    n, threshold = calibrate(styles)
    zh, zz, _ = feat("L")
    net = load()[1]
    details = []
    summary = []
    for task, ids, v, labels in banks(zh, net):
        records = list(evaluate(task, ids, v, labels, zh, zz, styles, threshold))
        for mode in ("all", "same", "strong"):
            obs = [r for r in records if mode == "all" or r[mode]]
            summary.append(
                dict(
                    task=task,
                    method=mode,
                    calibration=n,
                    cut=round(threshold, 8),
                    n=len(records),
                    kept=len(obs),
                    hits=sum(r["match"] == "1" for r in obs) if labels else "-",
                )
            )
        details.extend(records)
    writeout("filter.tsv", details)
    writeout("filter_counts.tsv", summary)


if __name__ == "__main__":
    run()
