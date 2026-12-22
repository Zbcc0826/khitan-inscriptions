"""Cross-script comparison of the two 'matters' sequences; keep print symbols distinct."""

from collections import defaultdict
from itertools import product

from . import spacing
from .burial import at, normalize
from .core import APP, DATA, LOCAL, index, read, require, write
from .query import contiguous

BASE = DATA / "studies/affairs"
OUT = LOCAL / "affairs"
ANCHORED = ("122", "339-235", "251-154")
EXTRA = ("251-099", "081", "262", "159")
# These are proposed block boundaries. They never replace zfinal or its reading grades.
PAIRS = [
    ("affairs3", "E49C E699 E846", "262-244-254"),
    ("affairs4", "E49C E699 E846 E600", "262-244-254-341"),
    ("years", "E518 E69C", "122-244"),
    ("years_marked", "E518 E69C E600", "122-244-341"),
    ("titles", "E79D E69C", "339-235-244"),
    ("titles_marked", "E79D E69C E600", "339-235-244-341"),
    ("generations_marked", "E760 E69C E600", "251-154-244-341"),
    ("days", "E2E7 E5E3 E600", "159-222-341"),
    ("matters_short", "E49C E699", "262-244"),
    ("matters_no_d", "E49C E699 E600", "262-244-341"),
    ("simple_marked", "E49C E600", "262-341"),
]


def complete(r):
    return r["num"] if str(r["ok"]) == "1" else "□"


def windows(rows):
    study = {x[2] for x in PAIRS}
    for run in contiguous(map(normalize, rows), True):
        seq = list(map(complete, run))
        for j, t in enumerate(seq):
            if t == "□":
                continue

            def neighbor(k):
                return seq[j + k] if 0 <= j + k < len(seq) else ""

            kind = []
            if t in ("133-051-174", "133-051-175"):
                kind.append("adjective_trial")
            if t in ("309-261-311-222", "309-261-288", "316-261-311-222", "316-261-288"):
                kind.append("right_trial")
            if t in study:
                kind.append("comparison")
            if t.startswith("262-244-") or t == "262-244":
                kind.append("family")
            if t == "262-244" and neighbor(1) in ("254", "254-341"):
                kind.append("split")
            if "-244-254-" in "-" + t + "-":
                kind.append("s_d")
            if t in ("254", "254-341"):
                kind.append("free")
            if t.endswith("-244-341"):
                kind.append("s_er")
            if kind:
                yield dict(
                    at=at(run[j]),
                    group=run[j].get("work", run[j].get("holdout", "")),
                    kind=" ".join(kind),
                    left2=neighbor(-2),
                    left=neighbor(-1),
                    word=t,
                    right=neighbor(1),
                    right2=neighbor(2),
                )


def large():
    printed = read(APP / "zhun/zfinal.tsv")
    shape = index(read(APP / "zhun/zglyph.tsv"), "symbol")

    def where(q):
        x = printed[q]
        return x["line"] + "." + x["place"]

    seq = [r["symbol"] for r in printed]
    # Do not join over a proposed missing slot, even when the sequence of printed positions is intact.
    aligned = read(APP / "zhun/zchosen.tsv")
    order = {t["addr"]: j for j, t in enumerate(aligned) if t["grade"] != "?"}
    require(len(order) == len(printed) == 1430, "Unexpected print mapping")
    spans = []
    for j, t in enumerate(seq):
        if t not in {"E699", "E69C", "E846", "E49C"}:
            continue
        ref = shape[t]
        around = [
            seq[k] if 0 <= k < len(seq) and order[where(k)] - order[where(j)] == k - j else ""
            for k in range(j - 2, j + 3)
        ]
        spans.append(
            dict(
                at=where(j),
                page=printed[j]["pdf"],
                left2=around[0],
                left=around[1],
                symbol=t,
                right=around[3],
                right2=around[4],
                A=ref["old"],
                grade=ref["grade"],
                rect=printed[j]["box"],
            )
        )
    pairs = {}
    for key, s, w in PAIRS:
        addr = []
        q = s.split()
        for j in range(len(seq) - len(q) + 1):
            if seq[j : j + len(q)] != q:
                continue
            end = j + len(q) - 1
            if order[where(end)] - order[where(j)] != len(q) - 1:
                continue
            # For the short control keep all two-sign prefixes. For three stems distinguish
            # the bare and the overtly marked alternatives by the next printed symbol.
            if (
                key in ("years", "titles", "affairs3")
                and seq[end + 1 : end + 2] == ["E600"]
                and order[where(end + 1)] == order[where(end)] + 1
            ):
                continue
            addr.append(where(j) + "–" + where(end))
        pairs[key] = addr
    return spans, pairs


def alternatives(rows):
    families = [
        ("tail", [("254", x) for x in ("269", "252", "341", "348", "349", "340")]),
        ("following", list(product(("309", "316"), ("261-311-222", "261-288")))),
        ("head", [(x, "244-254") for x in ("262", "172", "176", "340")]),
        ("marked", [(x, "244-254-341") for x in ("262", "172", "176", "340")]),
    ]
    seq = [(t, complete(t).split("-")) for t in rows if complete(t) != "□"]
    for kind, spec in families:
        for x, y in spec:
            for rule in ["noninitial", "fourth", "pair_end"] if kind == "tail" else ["whole"]:
                if rule == "noninitial":
                    ok = [t for t, v in seq if len(v) > 1 and v[-1] == y]
                elif rule == "fourth":
                    ok = [t for t, v in seq if len(v) == 4 and v[-1] == y]
                elif rule == "pair_end":
                    ok = [t for t, v in seq if v[-2:] == [x, y]]
                else:
                    ok = [t for t, v in seq if "-".join(v) == x + "-" + y]
                yield dict(
                    kind=kind,
                    rule=rule,
                    trial=(x + "-" + y if rule in ("whole", "pair_end") else y),
                    count=len(ok),
                    works=len({t["work"] for t in ok}),
                    types=len({t["num"] for t in ok}),
                    first=" | ".join(at(t) for t in ok[:5]),
                )


def lengths(rows):
    """Does the apparent support for 254-341 extend to blocks of size four?"""
    seq = [(r, complete(r).split("-")) for r in rows if "-" in complete(r)]
    for n in [0, *sorted({len(parts) for _, parts in seq})]:
        pool = [(t, v) for t, v in seq if not n or len(v) == n]
        selected = [(t, v) for t, v in pool if v[-2] == "254"]
        counts = defaultdict(int)
        for _, parts in selected:
            counts[parts[-1]] += 1
        by_count = sorted(counts.items(), key=lambda x: (-x[1], x[0]))
        yield dict(
            size=n or "all",
            total=len(pool),
            all341=sum(v[-1] == "341" for _, v in pool),
            before254=len(selected),
            types=len({t["num"] for t, _ in selected}),
            works=len({t["work"] for t, _ in selected}),
            end341=counts["341"],
            end269=counts["269"],
            end252=counts["252"],
            endings=" ".join(f"{k}={v}" for k, v in by_count),
            examples=" | ".join(f"{at(t)} {v[-1]}" for t, v in selected) if n else "",
        )


def er_patterns(rows):
    """Ask which exact substitutions also occur elsewhere. No glyph is normalised."""
    pool = defaultdict(list)
    for row in rows:
        word = complete(row)
        if word != "□":
            pool[word].append(row)
    pairs = []
    targets = [t for rs in pool.values() for t in rs if "269" in t["num"].split("-")]
    for row in targets:
        w = row["num"]
        for c in ("341", "311", "252", "347", "107"):
            other = "-".join(c if part == "269" else part for part in w.split("-"))
            all_rows = pool.get(other, [])
            away = [t for t in all_rows if t["work"] != row["work"]]
            pairs.append(
                dict(
                    at=at(row),
                    group=row["work"],
                    original=w,
                    substitute=c,
                    candidate=other,
                    total=len(all_rows),
                    groups=len({t["work"] for t in all_rows}),
                    elsewhere=len(away),
                    works=len({t["work"] for t in away}),
                    examples=" | ".join(at(t) for t in away),
                )
            )
    final = [r for r in targets if r["num"].endswith("-269")]
    heads = sorted({r["num"].rsplit("-", 1)[0] for r in final})
    excluded = {r["work"] for r in final}
    tails = []
    for mode, skip in [("all", set()), ("held", excluded)]:
        for head in heads:
            for word, subset in sorted(pool.items()):
                if len(word.split("-")) != 2 or not word.startswith(head + "-"):
                    continue
                subset = [t for t in subset if t["work"] not in skip]
                if subset:
                    tails.append(
                        dict(
                            mode=mode,
                            head=head,
                            tail=word.split("-")[-1],
                            count=len(subset),
                            works=len({t["work"] for t in subset}),
                            first=at(subset[0]),
                        )
                    )
    return pairs, tails


def tables(rows):
    rows = list(map(normalize, rows))
    all_words = defaultdict(list)
    groups = set()
    slots = defaultdict(lambda: defaultdict(list))
    for r in rows:
        group = r["work"]
        groups.add(group)
        word = complete(r)
        if word == "□":
            continue
        all_words[word].append((group, at(r)))
        parts = word.split("-")
        if len(parts) >= 3:
            root = "-".join(parts[:-2])
            tail = "-".join(parts[-2:])
            slots[root][tail].append((group, at(r)))
    groups = sorted(groups)
    tails = []
    for root in (*ANCHORED, *EXTRA):
        for tail, items in sorted(slots[root].items()):
            tails.append(
                dict(
                    root=root,
                    tail=tail,
                    count=len(items),
                    works=len({k for k, pos in items}),
                    locations=" | ".join(t for g, t in items),
                )
            )
    sensitivity = []
    cases = [("all", "", ANCHORED)]
    cases.extend(("drop_work", key, ANCHORED) for key in groups)
    cases.extend(("drop_stem", tag, tuple(t for t in ANCHORED if tag != t)) for tag in ANCHORED)
    cases.extend(("add_stem", tag, ANCHORED + (tag,)) for tag in ("081", "262"))
    cases.append(("variant", "251-099", (*ANCHORED[:2], "251-099")))
    for how, name, roots in cases:
        omitted = name if how == "drop_work" else None
        bank = [{k for k, v in slots[w].items() if any(g != omitted for g, t in v)} for w in roots]
        shared = sorted(set.intersection(*bank))
        sensitivity.append(
            dict(
                mode=how,
                exclude_or_test=name,
                roots=" ".join(roots),
                sizes=" ".join(str(len(b)) for b in bank),
                n=len(shared),
                shared=" ".join(shared),
            )
        )
    spans, matches = large()
    er_pairs, er_tails = er_patterns(rows)
    joined = []
    for key, s, w in PAIRS:
        items = all_words[w]
        joined.append(
            dict(
                test=key,
                large=s,
                large_n=len(matches[key]),
                at=" | ".join(matches[key]),
                small=w,
                small_n=len(items),
                works=len({g for g, t in items}),
                examples=" | ".join(t for g, t in items),
            )
        )
    w = list(windows(rows))
    left = [t for t in w if "adjective_trial" in t["kind"]]
    return dict(
        preceding=left,
        alternatives=list(alternatives(rows)),
        lengths=list(lengths(rows)),
        er_pairs=er_pairs,
        er_tails=er_tails,
        large=spans,
        bridge=joined,
        windows=w,
        tails=tails,
        sensitivity=sensitivity,
        **spacing.tables(),
    )


def run(rows, folder=OUT):
    folder.mkdir(exist_ok=True, parents=True)
    res = tables(rows)
    for name, records in res.items():
        file = name + ".tsv"
        require(records, "Empty table " + name)
        write(folder / file, records)
        require(read(folder / file) == read(BASE / file), "Inspect " + file)
    return {name: len(r) for name, r in res.items()}
