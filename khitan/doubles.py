"""Exact comparison under conditional placement of double blocks.
The order is the source order. The unit is the written block, not a grapheme.
"""

import collections
import itertools
from fractions import Fraction
from functools import lru_cache


def known(t):
    return t and all(0x18B00 <= ord(c) <= 0x18CFF for c in t)  # code chart, *Unicode*, not sign numbers


def rowset(a):
    G = collections.defaultdict(list)
    for x in a:
        r = G[x["doc"], int(x["line"])]
        assert int(x["slot"]) == len(r) + 1
        r.append(x)
    return G


def dbl(rows):
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        if (
            a["numbers"] != "378"
            and known(a["token"])
            and (a["token"] == b["token"] or b["numbers"] == "378")
        ):
            yield i, "〃" if b["numbers"] == "378" else "实"


def seen(R, storage=(), omit=()):
    by = {}
    for (n, j), rows in R.items():
        if n in omit:
            continue
        a = [i for i, k in dbl(rows) if not storage or k in storage]
        if not a:
            continue
        assert all(x + 1 < y for x, y in zip(a, a[1:])), (n, j, a)
        by[n, j] = a
    return by


def stats(R):
    e = []
    f = []
    m = []
    g = []
    for (n, j), rows in R.items():
        for i, x in enumerate(rows):
            if x["numbers"] == "378":
                g.append(
                    dict(
                        doc=n,
                        line=j,
                        slot=i + 1,
                        prev=rows[i - 1]["numbers"] if i else "",
                        clear=int(i > 0 and known(rows[i - 1]["token"])),
                        src=x["source"],
                        new=x["action"],
                    )
                )
        for i, k in dbl(rows):
            r = rows[i]
            b = rows[i + 1]
            q = dict(
                doc=n,
                line=j,
                edition=r["edition_line"],
                slot=i + 1,
                numbers=r["numbers"],
                kind=k,
                group=r["holdout"],
                before=" ".join(y["numbers"] for y in rows[max(0, i - 2) : i]),
                after=" ".join(y["numbers"] for y in rows[i + 2 : i + 4]),
                newleft=r["action"],
                newright=b["action"],
            )
            e.append(q)
            for i2, k2 in dbl(rows):
                if i2 > i:
                    s = rows[max(0, i - 2) : i2 + 2]
                    w = " ".join(o["numbers"] for o in s)
                    qq = dict(
                        doc=n,
                        line=j,
                        edition=r["edition_line"],
                        slot1=i + 1,
                        slot2=i2 + 1,
                        spacing=i2 - i,
                        kinds=k + k2,
                        start=max(i - 1, 1),
                        span=w,
                        complete=int(
                            i > 1 and i2 == i + 4 and len(s) == 8 and all(known(u["token"]) for u in s)
                        ),
                        new=" ".join(o["slot"] for o in s if o["action"]),
                    )
                    f.append(qq)
                    if i2 - i == 4:
                        m.append(qq)
    return e, f, m, g


@lru_cache(maxsize=512)
def one(avail, k, rule):
    ds = collections.defaultdict(collections.Counter)
    total = 0
    for z in itertools.combinations(avail, k):
        if any(x + 1 >= y for x, y in zip(z, z[1:])):
            continue
        if rule and collections.Counter(x % rule[0] for x in z) != collections.Counter(rule[1]):
            continue
        total += 1
        for d, c in collections.Counter(y - x for x, y in itertools.combinations(z, 2)).items():
            ds[d][c] += 1
    assert total
    for v in ds.values():
        v[0] = total - sum(v.values())
    return total, ds


def joint(p, q):
    u = collections.Counter()
    for i, n in p.items():
        for j, m in q.items():
            u[i + j] += n * m
    return u


def calc(R, storage=(), omit=(), split=False, phase=1, fixdict=None):
    # If split, additionally condition on the number of pairs per continuous run.
    obs = collections.Counter()
    mod = []
    a = seen(R, storage, omit)
    nrows = 0
    nr = 0
    for key, inds in a.items():
        if len(inds) < 2:
            continue
        nrows += 1
        L = R[key]
        pos = tuple(i for i in range(len(L) - 1) if known(L[i]["token"]) and known(L[i + 1]["token"]))
        assert set(inds) <= set(pos)
        sets = [pos]
        if split:
            sets = [
                tuple(x for _, x in g)
                for _, g in itertools.groupby(enumerate(pos), lambda t: t[1] - t[0])
            ]
        for avail in sets:
            js = [x for x in inds if x in avail]
            if len(js) < 2:
                continue
            nr += 1
            obs.update(y - x for x, y in itertools.combinations(js, 2))
            if fixdict:
                avail = tuple(i for i in avail if i not in fixdict.get(key, set()))
            rule = (phase, tuple(i % phase for i in js)) if phase > 1 else None
            mod.append(one(avail, len(js), rule))
    tree = []
    for d in sorted(set(d for tt, H in mod for d in H)):
        dist = {0: 1}
        for t, H in mod:
            if d in H:
                dist = joint(dist, H[d])
        o = obs[d]
        all0 = sum(dist.values())
        e = Fraction(sum(k * m for k, m in dist.items()), all0)
        t = Fraction(sum(m for k, m in dist.items() if k >= o), all0)
        tree.append(dict(d=d, obs=o, expected=float(e), p=float(t), num=t.numerator, den=t.denominator))
    k = len(tree)
    return [
        dict(nrow=nrows, segments=nr, pairs=sum(obs.values()), tests=k, **r, adj=min(1, r["p"] * k))
        for r in tree
    ]
