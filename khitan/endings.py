"""Cross-inscription controls for the shape of the Han modifier. Do not collapse versions."""

from collections import Counter, defaultdict
from itertools import combinations, product

from .burial import at, normalize
from .core import CAT, DATA, index, read, require
from .query import contiguous

HERE = DATA / "studies" / "ling"
QUERIES = tuple(
    "-".join(x) for x in product(("162-362", "104-362", "015"), ("118", "246"), ("097", "262", "041"))
)
ELIGIBLE = set(QUERIES)
CUTOFF = 0.22


def expect(next_word, second):
    if (
        next_word == "332"
        or next_word == "241"
        and (second == "028-289" or second.startswith("028-289-"))
    ):
        return "097"
    if next_word in ("339-235", "068-334"):
        return "262"
    return ""


def contexts(rows):
    for block in contiguous((normalize(v) for v in rows), across=True):
        words = [x["num"] for x in block]
        for i, key in enumerate(words):
            if key.split("-")[0] not in ("104", "162", "015"):
                continue
            for n in range(1, min(4, len(words) - i) + 1):
                text = words[i : i + n]
                w = "-".join(text)
                if w in ELIGIBLE:
                    following = (words[i + n : i + n + 2] + ["", ""])[:2]
                    pred = expect(*following)
                    end = w.split("-")[-1]
                    yield dict(
                        at=at(block[i]),
                        last=at(block[i + n - 1]),
                        holdout=block[i].get("work", block[i].get("holdout", "")),
                        original=" ".join(text),
                        tail=w[-7:],
                        right=following[0],
                        right2=following[1],
                        expected=pred,
                        agrees=("yes" if pred == end else "no") if pred else "",
                    )
                if len(w.split("-")) >= 4:
                    break


def cross(data):
    """Attach alternative readings by a small, explicit apparatus, never by model predictions."""
    frozen = index(data, "at")
    source = read(HERE / "endings.tsv")
    token = index(source, "id")
    checks = index(read(HERE / "rank.tsv"), "id")
    require(set(token) == set(checks), "Unpaired crop")
    groups = defaultdict(list)
    for r in source:
        groups[r["at"]].append(r)
    refs = index(read(CAT / "items.tsv"), "id")
    require(
        set(groups) - set(frozen) == {"Ling 16.24", "UYE 9", "K.DIL 7"}
        and not set(frozen) - set(groups),
        "New comparison required",
    )
    result = []
    for pos, rr in groups.items():
        if pos == "Ling 16.24":
            rr = [x for x in rr if x["id"] == "Ling16new"]
        a = rr[0]
        item = a["item"]
        require(len({(x["item"], x["printed"], x["next"]) for x in rr}) == 1, pos)
        base = frozen.get(pos, {})
        if base:
            require(
                base["right"] == a["next"] and (a["printed"] == base["tail"] or pos == "Nan 27.42"), pos
            )
        prior = base.get("tail", "067-097" if pos == "Ling 16.24" else "")
        result.append(
            dict(
                at=pos,
                item=item,
                provenance=(
                    "comparison" if not prior else "different" if prior != a["printed"] else "same"
                ),
                base=prior,
                form=a["printed"],
                right=a["next"],
                disputed=int(refs[item]["status"] == "有争议"),
                image=" ".join(x["id"] for x in rr),
            )
        )
    return result


def agreement(rows):
    """Two readings of one location or two occurrences on the same stone do not make a pair."""
    for subset in ("all", "no_disputed"):
        kept = [x for x in rows if subset == "all" or not int(x["disputed"])]
        pairs = [
            (x, y)
            for x, y in combinations(kept, 2)
            if x["item"] != y["item"] and x["right"] == y["right"]
        ]
        for basis in ("base", "form"):

            def tail(r):
                return r[basis] or r["form"]

            yield dict(
                subset=subset,
                basis=basis,
                contexts=len(kept),
                pairs=len(pairs),
                same_penultimate=sum(tail(x)[:3] == tail(y)[:3] for x, y in pairs),
                same_final=sum(tail(x)[-3:] == tail(y)[-3:] for x, y in pairs),
                sources=" ".join(
                    f"{k}={n}" for k, n in sorted(Counter(x["right"] for x, y in pairs).items())
                ),
            )


KEY = ("ref", "page", "word", "n")


def reviewed():
    """Only explicit second-round tests can add evidence for or against a prediction."""

    def keyed(name):
        table = read(HERE / (name + ".tsv"))
        lookup = {tuple(row[j] for j in KEY): row for row in table}
        require(len(table) == len(lookup), name + " duplicated key")
        return lookup

    frames = keyed("frames")
    review = keyed("review")
    require(frames.keys() == review.keys(), "Missing or extra reading")
    pages = {(row["ref"], row["page"]) for row in read(DATA / "studies/gather/pages.tsv")}
    items = index(read(CAT / "items.tsv"), "id")
    counts = Counter()
    checked = set()
    for key, frame in frames.items():
        r = review[key]
        ref, pg, query, n = key
        require(query in ELIGIBLE and (ref, pg) in pages and 1 <= int(n) <= 7, key)
        require(
            float(frame["score"]) > CUTOFF and min(float(frame[j]) for j in ("x", "y", "size")) > 0, key
        )
        require((r["item"] in items or r["category"] == "mention") and r["where"] and r["note"], key)
        category = r["category"]
        require(
            category
            in (
                "exploration",
                "prior",
                "mention",
                "longer",
                "outside",
                "alternative",
                "supplied",
                "unclear",
                "variant",
                "test",
            ),
            key,
        )
        words = (r["after"].split() + ["", ""])[:2]
        prediction = expect(*words)
        if category == "test":
            ident = (r["item"], r["where"])
            require(ident not in checked and prediction, key)
            checked.add(ident)
            counts["matches" if prediction == query[-3:] else "misses"] += 1
        if category == "outside":
            require(not prediction, key)
        counts[category] += 1
    return dict(
        frames=len(frames),
        pages=len(set(k[:2] for k in frames)),
        counts=dict(counts),
        tests=len(checked),
    )
