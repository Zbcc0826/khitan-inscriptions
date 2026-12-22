"""Exploratory boundary checks on Zhun's aligned rubbing. One scan, no inferred blank slots."""

from collections import defaultdict
from itertools import combinations
from statistics import mean, median

from .core import APP, read, require


def net(a, b):
    return int(b["top"]) - int(a["bottom"])


def centre(a, b):
    return float(b["y"]) - float(a["y"])


def intact(z):
    return len({r["line"] for r in z}) == 1 and all(t["grade"] != "?" for t in z)


def inprint(z):
    printbank = {(r["line"], r["place"]): r for r in read(APP / "zhun/zfinal.tsv")}
    for a, b in zip(z, z[1:]):
        if not intact([a, b]) or a["line"] in ("19", "30"):
            continue
        x, y = [printbank[t["line"], t["print"]] for t in (a, b)]
        require([t["symbol"] for t in [a, b]] == [t["symbol"] for t in [x, y]], "mismatch")
        if (x["pdf"], x["row"]) != (y["pdf"], y["row"]) or not y["gap"]:
            continue
        v = float(y["gap"])
        if abs(v) <= 0.2 or v >= 2:
            yield dict(
                line=a["line"],
                after=a["addr"],
                points=y["gap"],
                wide=int(v >= 2),
                net=net(a, b),
                centre=centre(a, b),
            )


def calibration(records):
    for method in ("net", "centre"):
        for line in ["all"] + sorted({r["line"] for r in records}, key=int):
            close, wide = [
                [
                    r[method]
                    for r in records
                    if (line == "all" or r["line"] == line) and r["wide"] == label
                ]
                for label in (0, 1)
            ]
            if not (close and wide):
                continue
            pairs = [(a > b) + 0.5 * (a == b) for a in wide for b in close]
            yield dict(
                method=method,
                line=line,
                tight=len(close),
                wide=len(wide),
                med_tight=median(close),
                med_wide=median(wide),
                comparisons=len(pairs),
                order=round(mean(pairs), 6),
            )


def scores(z):
    for j in range(1, len(z) - 2):
        for n in range(2, 6):
            w = z[j - 1 : j + n + 1]
            if len(w) != n + 2 or not intact(w):
                continue
            result = dict(at=z[j]["addr"], n=n, reading=" ".join(t["symbol"] for t in w[1:-1]))
            for name, f in [("net", net), ("centre", centre)]:
                d = [f(a, b) for a, b in zip(w, w[1:])]
                result[name + "_series"] = " ".join(str(s) for s in d)
                result[name] = min(d[0], d[-1]) - max(d[1:-1])
            yield result


def ranking(records):
    for r in records:
        if r["at"] not in ["19.21", "30.23"]:
            continue
        peers = [s for s in records if s["n"] == r["n"]]
        for method in ("net", "centre"):
            yield dict(
                at=r["at"],
                n=r["n"],
                method=method,
                series=r[method + "_series"],
                score=r[method],
                windows=len(peers),
                positive=sum(t[method] > 0 for t in peers),
                better=sum(t[method] > r[method] for t in peers),
                tied=sum(t[method] == r[method] for t in peers),
            )


def repeats(z, records):
    by = defaultdict(dict)
    for t in records:
        by[t["at"]][t["n"]] = t
    templates = defaultdict(list)
    for j, r in enumerate(z):
        if len(by.get(r["addr"], ())) == 4:
            templates[by[r["addr"]][3]["reading"]].append(j)

    def best(j, method):
        d = by[z[j]["addr"]]
        peak = max(t[method] for t in d.values())
        return " ".join(str(n) for n, t in d.items() if t[method] == peak), peak

    for pattern, places in templates.items():
        for i, j in combinations(places, 2):
            if z[i - 1]["symbol"] == z[j - 1]["symbol"] or z[i + 3]["symbol"] == z[j + 3]["symbol"]:
                continue
            for method in ("net", "centre"):
                a, p = best(i, method)
                b, q = best(j, method)
                yield dict(
                    triplet=pattern,
                    a=z[i]["addr"],
                    b=z[j]["addr"],
                    method=method,
                    best_a=a,
                    best_b=b,
                    score_a=p,
                    score_b=q,
                    three_four=int({a, b} == {"3", "4"}),
                    both_positive=int(min(p, q) > 0),
                    intersecting=int(j - i < 7),
                )


def tables():
    z = read(APP / "zhun/zchosen.tsv")
    matches = list(inprint(z))
    records = list(scores(z))
    return dict(
        gaps=matches,
        calibration=list(calibration(matches)),
        segments=records,
        boundaries=list(ranking(records)),
        repeats=list(repeats(z, records)),
    )
