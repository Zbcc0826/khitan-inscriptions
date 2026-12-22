"""Test the proposed focus use of 119. Only Python 3.10+ standard library.
Use the reconstructed extended layer. The script never replaces source data.
The preceding two signs and all word boundaries are literal. The transcribed
glosses and our semantic hypotheses are NOT included in the matching rules.
"""

import csv
import json
import math
from collections import Counter, defaultdict
from fractions import Fraction

from .core import CORPUS

D = CORPUS


def read(f):
    with (D / f).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write(p, rs):
    if not rs:
        return
    with p.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rs[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rs)


def loc(r):
    return str(r["doc"]) + " " + r["edition"] + "." + r["slot"]


def fmt(rs):
    return " ".join(t["num"] if t["ok"] == "1" else "□" for t in rs)


def samples(data, separate=False):
    by = defaultdict(list)
    for r in data:
        key = (r["doc"], r["line"] if separate else "*")
        by[key].append(r)
    for key, rows in by.items():
        n = key[0]
        for i, r in enumerate(rows):
            if r["ok"] == "1":
                yield n, rows, i, r


def check_structure(S):
    if not __debug__:
        raise RuntimeError("Run without -O")
    seen = set()
    for n, L, i, r in samples(S):
        a = (n, r["line"], r["slot"])
        assert a not in seen, a
        seen.add(a)
        if r["status"] == "行末补入":
            assert r["wtab"] == r["itab"] == r["num"]
    C = {r["sign"]: r["CWJ"] for r in read("codepoints.tsv")}
    for c, s in {
        "𘲌": "119",
        "𘮘": "280",
        "𘱆": "262",
        "𘬣": "026",
        "𘬤": "027",
        "𘭕": "067",
        "𘲀": "366",
        "𘭽": "112",
        "𘱦": "341",
    }.items():
        assert C[c] == s
    for r in S:
        if r["num"] in {"119", "262", "026", "027", "280", "280-140", "067-366-112-341"}:
            assert r["num"] == "-".join(C[c] for c in r["token"]), r


def triples(data, separate=False):
    for n, L, i, r in samples(data, separate):
        if i and i + 1 < len(L) and L[i - 1]["ok"] == L[i + 1]["ok"] == "1":
            yield n, L, i, L[i - 1]["num"], r["num"], L[i + 1]["num"]


def test(data, one=("026", "027"), separate=False):
    slots = Counter()
    allx = []
    pair1 = defaultdict(list)
    pair2 = defaultdict(list)
    bydoc = defaultdict(list)
    hits = []
    focus = Counter()
    for n, L, i, r in samples(data, separate):
        if r["num"] == "119":
            focus[n] += 1
            allx.append(
                dict(
                    at=loc(r),
                    left=fmt(L[max(0, i - 5) : i]),
                    target="119",
                    right=fmt(L[i + 1 : i + 6]),
                    origin=r["origin"],
                    status=r["status"],
                )
            )
        slots[r["num"]] += 1
    for n, L, i, a, b, c in triples(data, separate):
        if a in one:
            pair1[b, c].append(loc(L[i - 1]))
        if a == "280":
            pair2[b, c].append(loc(L[i - 1]))
        if b != "262":
            continue
        eligible = a in one or a == "280"
        bydoc[n].append((a, c, int(eligible)))
        if eligible:
            hits.append(
                dict(
                    at=loc(L[i - 1]),
                    N=loc(L[i]),
                    X=loc(L[i + 1]),
                    ABC=a + " " + b + " " + c,
                    prior=fmt(L[max(0, i - 3) : i - 1]),
                    after=fmt(L[i + 2 : i + 6]),
                )
            )
    shared = [
        dict(N=b, X=c, one=" / ".join(pair1[b, c]), el=" / ".join(pair2[b, c]))
        for b, c in sorted(set(pair1) & set(pair2))
    ]
    # Conditional reference. All three 119 on the right of 262 occupy the
    # selected left-context category. Permute right neighbours of 262 only
    # among valid triples *within each document*. No assumption that any words
    # are translated correctly. This is descriptive, chosen after exploration.
    cond = Fraction(1)
    groups = []
    for n, items in bydoc.items():
        t = len(items)
        k = sum(x for a, c, x in items)
        s = sum(c == "119" for a, c, x in items)
        h = sum(c == "119" and x for a, c, x in items)
        u = Fraction(math.comb(k, s), math.comb(t, s))
        groups.append(dict(doc=n, total=t, selected=k, daw=s, match=h, conditional=str(u)))
        cond *= u
    return dict(
        count={s: slots[s] for s in ["026", "027", "280", "262", "119"]},
        focal_inscriptions=len(focus),
        possible=len(data),
        readable=sum(slots.values()),
        types=len(slots),
        centers=sum(len(v) for v in bydoc.values()),
        num_one=len(pair1),
        num_el=len(pair2),
        shared=shared,
        context119=allx,
        head262=hits,
        doc_controls=groups,
        conditional_if_all=str(cond),
    )


def sensitivity(S):
    for desc, filter_fn, one, separate in [
        ("all", lambda r: True, ("026", "027"), False),
        ("unmarked_one", lambda r: True, ("026",), False),
        ("line_only", lambda r: True, ("026", "027"), True),
        ("no_end_insertions", lambda r: r["origin"] != "1985 外", ("026", "027"), False),
        ("drop_Dao", lambda r: r["doc"] != "Dao", ("026", "027"), False),
        ("drop_Ren", lambda r: r["doc"] != "Ren", ("026", "027"), False),
        ("drop_Zhong", lambda r: r["doc"] != "Zhong", ("026", "027"), False),
        ("drop_BOTH_eulogies", lambda r: r["doc"] not in ("Dao", "Ren"), ("026", "027"), False),
        (
            "no_restorations",
            lambda r: r["status"] not in ("补录", "改校", "行末补入"),
            ("026", "027"),
            False,
        ),
    ]:
        A = [x if filter_fn(x) else dict(x, ok="0") for x in S]
        t = test(A, one, separate)
        yield dict(
            version=desc,
            contexts=t["centers"],
            single=t["count"]["119"],
            one_el_NX="; ".join(i["N"] + " " + i["X"] for i in t["shared"]),
            distinct_after_280=t["num_el"],
            sites=" | ".join(i["at"] for i in t["head262"] if i["ABC"].endswith(" 119")),
        )


def matched(data):
    # Other left words with the same or nearby occurrence count.
    # Count candidate overlaps on *all* centres, including titles, not just 262.
    f = Counter(r["num"] for r in data if r["ok"] == "1")
    P = defaultdict(lambda: defaultdict(set))
    for n, L, i, a, b, c in triples(data):
        P[a][b, c].add(n)
    Q = {bc: P["026"].get(bc, set()) | P["027"].get(bc, set()) for bc in set(P["026"]) | set(P["027"])}
    ans = []
    for a, pairs in P.items():
        if not 6 <= f[a] <= 10:
            continue
        ix = [bc for bc in pairs if bc in Q and len(pairs[bc]) >= 2 and len(Q[bc] | pairs[bc]) >= 3]
        ans.append(
            dict(
                left=a, n=f[a], patterns=len(ix), details=" / ".join(b + " " + c for b, c in sorted(ix))
            )
        )
    return ans


def aux(S):
    for n, L, i, t in samples(S):
        x = t["num"]
        if x not in ("262", "119", "280", "280-140", "251-327") and not (
            x.startswith(("067-366-112", "067-366-349", "119-")) or x == "067-222"
        ):
            continue
        yield dict(
            point=loc(t),
            before=fmt(L[max(0, i - 3) : i]),
            candidate=x,
            after=fmt(L[i + 1 : i + 4]),
            origin=t["origin"],
            status=t["status"],
        )


def run(data, folder):
    check_structure(data)
    t = test(data)
    assert t["count"] == {"026": 65, "027": 15, "280": 8, "262": 106, "119": 6}
    assert t["shared"] == [{"N": "262", "X": "119", "one": "Zhong 34.6", "el": "Dao 30.31 / Ren 24.1"}]
    assert t["centers"] == 92 and len(t["head262"]) == 5 and t["conditional_if_all"] == "1/120"
    assert len(t["context119"]) == t["focal_inscriptions"] == 6
    m = matched(data)
    t["comparators"] = len(m)
    t["comparators_with_patterns"] = sum(x["patterns"] > 0 for x in m)
    folder.mkdir(parents=True, exist_ok=True)
    write(folder / "matched.tsv", m)
    write(folder / "contexts.tsv", list(aux(data)))
    write(folder / "sensitivity.tsv", list(sensitivity(data)))
    for k in ["doc_controls", "head262", "context119", "shared"]:
        write(folder / (k + ".tsv"), t[k])
    (folder / "result.json").write_text(
        json.dumps(t, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    return t
