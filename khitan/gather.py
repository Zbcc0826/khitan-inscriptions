"""Check an attendance formula. A position remains present even if its reading is unknown."""

from collections import Counter, defaultdict
from fractions import Fraction
from math import comb

from .burial import N, at, normalize
from .core import DATA, index, read, require, write
from .query import contiguous

HERE = DATA / "studies/gather"
D, W, Q, K, F, R = "162-067", "189-122", "026-244-334", "142-341", "162-339-033", "373"
DW = f"{D}-{W}"
ROLE = {D: "D", W: "W", Q: "Q", K: "K", F: "F", DW: "DW"}
EMPTY = {"", "□", "※"}


def observations(rows):
    for block in contiguous((normalize(r) for r in rows), across=True):
        seq = [r["num"] for r in block]
        for i, code in enumerate(seq):
            if code not in ROLE:
                continue
            row = block[i]

            def offset(t):
                return seq[i + t] if 0 <= i + t < len(seq) else ""

            yield dict(
                at=at(row),
                role=ROLE[code],
                holdout=row.get("work", row.get("holdout", "")),
                status=row.get("status", ""),
                left2=offset(-2),
                left1=offset(-1),
                right1=offset(1),
                right2=offset(2),
                right3=offset(3),
                n_dist=next((t for t in range(1, 13) if offset(t) in N), ""),
                close_dist=next((t for t in range(1, 13) if offset(t).startswith("186-149-051")), ""),
            )


def readable(x):
    return x not in EMPTY and not any(c in x for c in ("□", "※", "?"))


def contexts(obs):
    """Return *all* repeated (left, right) frames about W, not just the chosen example."""
    pairs = defaultdict(list)
    for r in obs:
        if r["role"] != "W" or not readable(r["right1"]):
            continue
        for s in dict.fromkeys((r["left1"], r["left2"])):
            if readable(s):
                pairs[s, r["right1"]].append(r)
    out = []
    for (l, r), group in sorted(pairs.items()):
        out.append(
            dict(
                left=l,
                right=r,
                count=len(group),
                groups=len({z["holdout"] for z in group}),
                points=" | ".join(z["at"] for z in group),
                between=" | ".join("∅" if z["left1"] == l else z["left1"] for z in group),
            )
        )
    return sorted(out, key=lambda z: (-z["groups"], -z["count"], z["left"], z["right"]))


def counts(obs):
    """Conditional shuffle of the right neighbour of W within holdout groups. Descriptive only."""
    tot = Counter(r["role"] for r in obs)
    cells = defaultdict(Counter)
    for r in obs:
        if r["role"] == "W":
            cells[r["holdout"]][(K in (r["left1"], r["left2"]), r["right1"] == R)] += 1
    parts = []
    prob = [Fraction(1)]
    for key, h in sorted(cells.items()):
        m = sum(h.values())
        l = sum(t for (a, b), t in h.items() if a)
        z = sum(t for (a, b), t in h.items() if b)
        both = h[True, True]
        parts.append(dict(holdout=key, W=m, K=l, R=z, both=both))
        cp = [Fraction(0) for _ in range(len(prob) + min(l, z))]
        for j in range(max(0, l + z - m), min(l, z) + 1):
            chance = Fraction(comb(z, j) * comb(m - z, l - j), comb(m, l))
            for i, p in enumerate(prob):
                cp[i + j] += p * chance
        prob = cp
    require(sum(prob) == 1, "permutation weights")
    totals = {k: sum(z[k] for z in parts) for k in ("W", "K", "R", "both")}
    return dict(
        tokens=dict(tot), overlap=totals, conditional_tail=str(sum(prob[totals["both"] :]))
    ), parts


def classify(r):
    """Require both blocks inside [anchor-12, anchor). Gap = untouched blocks after W."""
    if r["form"] not in ("split", "joint", "compact"):
        return r["form"]
    gap = int(r["gap"])
    require(gap >= 0, "bad gap")
    if r["form"] == "compact":
        return "layout" if gap + 1 <= 12 else "outside"
    return "hit" if gap + (2 if r["form"] == "split" else 1) <= 12 else "outside"


def audit():
    an = index(read(HERE / "locations.tsv"), "id")
    src = index(read(HERE / "inputs.tsv"), "id")
    for r in an.values():
        x, y, u, v = map(float, r["rect"].split(","))
        require(
            r["ref"] in src and x >= 0 and y >= 0 and u > x and v > y and int(r["page"]) >= 1, r["id"]
        )
    target = read(HERE.parent / "burial/external.tsv")
    external = read(HERE / "external.tsv")
    require(
        [r["item"] for r in target] == [r["item"] for r in external] and len(external) == 8,
        "denominator",
    )
    for r in external:
        require(classify(r) == r["result"], r["item"])
        require(all(an[k]["item"] == r["item"] for k in r["views"].split()), "unlinked view")
    answers = read(HERE / "predictions.tsv")
    for r in answers:
        require(all(k in an for k in r["views"].split()), "unlinked gap")
        result = (
            "unresolved" if not r["observed"] else ("hit" if r["observed"] == r["proposed"] else "miss")
        )
        require(result == r["result"], "gap outcome")
    return dict(
        gaps=Counter(r["result"] for r in answers),
        outside_text=Counter(r["result"] for r in external),
        regions=len(an),
    )


def run(rows, out):
    obs = list(observations(rows))
    frame = contexts(obs)
    summary, parts = counts(obs)
    require(len(obs) > 0 and len(frame) > 0, "empty input")
    write(out / "observations.tsv", obs)
    write(out / "frames.tsv", frame)
    write(out / "controls.tsv", parts)
    for file in ("observations.tsv", "frames.tsv", "controls.tsv"):
        require(read(out / file) == read(HERE / file), f"reference drift: {file}")
    # Only one pair can overlap in three groups given the observed margins.
    left = defaultdict(set)
    right = defaultdict(set)
    for r in obs:
        if r["role"] != "W":
            continue
        for key in ("left1", "left2"):
            if readable(r[key]):
                left[r[key]].add(r["holdout"])
        if readable(r["right1"]):
            right[r["right1"]].add(r["holdout"])
    possible = [(l, r) for l in left for r in right if len(left[l] & right[r]) >= 3]
    from .core import CAT, CORPUS

    items = index(read(CAT / "items.tsv"), "id")
    skip = sorted(
        r["doc"] for r in read(CORPUS / "documents.tsv") if items[r["key"]]["status"] == "有争议"
    )
    simple = [r for r in obs if r["at"].split()[0] not in skip]
    return dict(
        **summary,
        **audit(),
        frames=len(frame),
        possible=possible,
        repeated=[r for r in frame if r["groups"] > 1],
        skip=skip,
        reduced=counts(simple)[0],
        reduced_frames=[r for r in contexts(simple) if r["groups"] > 1],
    )
