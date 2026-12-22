"""Look for shape matches to Han transcriptions and unlisted spelling partners."""

import re
from collections import defaultdict

import numpy as np
from hanbench import feat, read, stats, unit
from hanc import R
from hanhold import lose
from hanlex import trad
from hantrain import embed, load, render
from hmap import topl, writeout


def loans(zh):
    # Exclude mixed entries and all initial/final components.
    # Use Han forms present among the same 3,022 types only.
    d = {}
    drop = []
    for row in read(R / "large.tsv"):
        s = row["chinese_transcription"].partition(" (")[0].replace("户", "戶")
        if not s:
            continue
        if not re.fullmatch(r"[\u3400-\u9fff](, [\u3400-\u9fff])*", s):
            continue
        options = set(s.split(", "))
        ids = {x for x in options if x in zh}
        if not ids:
            drop.append(row["number"])
            continue
        d[row["number"]] = (row["babelstone_pua"].split(), ids)
    print("No Han form in bank", drop)
    return d


def neighbors(zh):
    rows = read(R / "m_data_otake2020_loan_spellings.tsv")
    graph = defaultdict(set)
    for r in rows:
        spelling = r["spelling"]
        ch = trad(r["hanzi"])
        if re.fullmatch(r"[0-9]{3}( [0-9]{3})*", spelling) and len(ch) == 1 and ch in zh:
            graph[spelling].add(ch)
    out = defaultdict(set)
    for g in graph.values():
        for a in g:
            out[a].update(g - {a})
    return out


def run():
    zh, zz, _ = feat("L")
    net = load()[1]
    d = loans(zh)
    graph = neighbors(zh)
    cp = sorted(set(c for x, y in d.values() for c in x))
    arr = render(R / "bslg.ttf", [chr(int(t, 16)) for t in cp])
    assert (arr.max((1, 2)) > 0).all()
    vis = dict(zip(cp, embed(net, arr)))
    scores = []
    detail = []
    for scheme in ("direct", "same_spelling"):
        labels = {}
        for tag, (cps, chars) in d.items():
            allowed = chars if scheme == "direct" else set.union(*(graph[x] for x in chars)) - chars
            if allowed:
                labels[tag] = sorted(allowed)
        types = list(labels)
        # Keep one answer SET per source ID (overlaps allowed, ties use average ranks).
        # For the second test all original alts are removed as valid answers.
        for mode in ("first", "mean"):
            latent = unit(
                np.stack(
                    [
                        np.mean([vis[c] for c in (d[t][0][:1] if mode == "first" else d[t][0])], axis=0)
                        for t in types
                    ]
                )
            )
            v = latent @ zz.T
            closed = np.stack(
                [v[:, [zh.index(x) for x in labels[t]]].max(axis=1) for t in types], axis=1
            )
            q = stats(closed, scheme + " " + mode)
            r = lose(closed).diagonal()
            opened = lose(v)
            f = np.array([min(opened[j, zh.index(c)] for c in labels[t]) for j, t in enumerate(types)])
            scores.append(
                dict(
                    scheme=scheme,
                    mode=mode,
                    **q,
                    open_n=len(zh),
                    open_first=int(sum(f == 1)),
                    open_5=int(sum(f <= 5)),
                    open_median=float(np.median(f)),
                )
            )
            print(
                len(zh),
                sum(f == 1),
                sum(f <= 5),
                np.median(f),
                [(t, zh[v[j].argmax()], str(f[j])) for j, t in enumerate(types) if f[j] <= 15],
            )
            for j, t in enumerate(types):
                detail.append(
                    dict(
                        scheme=scheme,
                        mode=mode,
                        number=t,
                        variants=len(d[t][0]),
                        alternatives=len(labels[t]),
                        rank=r[j],
                        first=types[closed[j].argmax()],
                        open_rank=float(f[j]),
                        open_first5=topl(v[j], zh),
                    )
                )
    writeout("loans.tsv", detail)
    writeout("loan_statistics.tsv", scores)


if __name__ == "__main__":
    run()
