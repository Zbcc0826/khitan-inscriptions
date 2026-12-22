"""First-component masking. Grouped holdout on suffix + immediate next block."""

from collections import Counter, defaultdict

from .core import legible as valid
from .core import number as spell


def addr(k):
    return f"{k[0]}{k[1]}.{k[2]}"


def before(k, step):
    return k[0], k[1], k[2] + step


def trials(T, G, direction=1, mode="both", exclude=()):
    # Use original full shapes. No answer is propagated.
    pool = defaultdict(list)
    selected = {}
    for k, w in T.items():
        v = T.get(before(k, direction), "")
        if k in exclude or before(k, direction) in exclude:
            continue
        if len(w) < 2 or not valid(v):
            continue
        if not valid(w) and not (w.startswith("□") and valid(w[1:])):
            continue
        key = (len(w), w[1:] if mode != "neighbor" else "", v if mode != "suffix" else "")
        selected[k] = key
        if valid(w):
            pool[key].append(k)
    for k, key in selected.items():
        src = [j for j in pool[key] if G[j[0]] != G[k[0]]]
        w = T[k]
        v = T[before(k, direction)]
        types = sorted({T[s] for s in src})
        status = (
            "none"
            if not types
            else "many"
            if len(types) > 1
            else "propose"
            if not valid(w)
            else "hit"
            if w == types[0]
            else "miss"
        )
        yield dict(
            loc=addr(k),
            doc=k[0],
            known=int(valid(w)),
            length=len(w),
            word=spell(w),
            tail=spell(w[1:]),
            next=spell(v),
            status=status,
            types=" ".join(map(spell, types)),
            n=len(src),
            sources=" ".join(map(addr, src)),
            groups=len({G[t[0]] for t in src}),
        )


def summary(rows):
    C = Counter(r["status"] for r in rows)
    return dict(
        total=len(rows),
        none=C["none"],
        many=C["many"],
        correct=C["hit"],
        wrong=C["miss"],
        proposals=C["propose"],
        keys=len({(r["tail"], r["next"]) for r in rows}),
    )


def compare(T):
    part = {"311-168": "S", "311-168-339": "S", "311-151-290": "P"}
    rows = []
    for k, w in T.items():
        if spell(w) not in part:
            continue
        i = before(k, -1)
        left = T.get(i, "")
        rows.append(
            dict(
                doc=k[0],
                target=addr(k),
                side=part[spell(w)],
                form=spell(w),
                left=spell(left),
                previous=addr(i) if left else "",
                valid=int(valid(left)),
                ends254=int(spell(left).split("-")[-1] == "254"),
                study=int(spell(left) in ("131-108", "131-108-254")),
            )
        )
    f = [x for x in rows if x["valid"]]

    def count(f):
        return {
            s: [sum(t["ends254"] for t in f if t["side"] == s), sum(t["side"] == s for t in f)]
            for s in "SP"
        }

    z = count(f)
    base = [r for r in f if not r["study"]]
    leave = [count([r for r in base if r["doc"] != n]) for n in {x["doc"] for x in f}]
    pairs = defaultdict(list)
    for row in f:
        pairs[row["left"]].append(row)
    matched = sorted([s for s in pairs if s + "-254" in pairs])
    result = {
        "all": z,
        "exclude_focus": count(base),
        "matched": matched,
        "num_docs_tested": len(leave),
        "direction_after_drop_one": sum(z["S"][0] * z["P"][1] < z["P"][0] * z["S"][1] for z in leave),
    }

    return result
