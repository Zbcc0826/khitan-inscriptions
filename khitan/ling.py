"""Concordance for the Qinghemen fragment and two independent controls. No imputation."""

from collections import Counter

from . import endings
from .burial import at, normalize
from .core import DATA, index, read, require, write
from .query import contiguous

HERE = DATA / "studies/ling"
HAN = {
    "162-362-118-262": "A",
    "162-362-246-262": "B",
    "104-362-246-262": "C",
    "015-246-262": "D",
    "162-246-262": "uncertain",
}
PROBE = {
    "162-264": "cheng",
    "025-189-098": "self",
    "308-261-051-122": "make",
    "052-334-341": "record",
    "052-334-020": "record_y",
    "321-261-051-122": "stem_321",
    "320-261-051-122": "stem_320",
    "321-261-051-098-222": "stem_321_long",
    "320-261-051-098-222": "stem_320_long",
}


def windows(rows):
    """Keep original group breaks. A run cannot cross a gap, an edition or a lacuna."""
    for block in contiguous((normalize(r) for r in rows), across=True):
        seq = [r["num"] for r in block]
        for i, code in enumerate(seq):

            def event(kind, tag, n):
                def relative(rel):
                    pos = i + (n - 1 if rel > 0 else 0) + rel
                    return seq[pos] if 0 <= pos < len(seq) else ""

                return dict(
                    at=at(block[i]),
                    end=at(block[i + n - 1]),
                    holdout=block[i].get("work", block[i].get("holdout", "")),
                    kind=kind,
                    tag=tag,
                    n=n,
                    word=" ".join(seq[i : i + n]),
                    left=relative(-1),
                    right=relative(1),
                    right2=relative(2),
                )

            if code in PROBE:
                yield event("probe", PROBE[code], 1)
            if not code or code.split("-")[0] not in ("162", "104", "015"):
                continue
            for k in range(1, min(4, len(seq) - i) + 1):
                w = "-".join(seq[i : i + k])
                if w in HAN:
                    yield event("modifier", HAN[w], k)
                if len(w.split("-")) >= 4:
                    break


def summary(hits):
    s = Counter()
    for w in hits:
        if w["kind"] == "modifier":
            s["mod_" + w["tag"]] += 1
            if w["tag"] != "uncertain":
                s["modifier"] += 1
                s["modifier_cheng"] += int(w["right"] == "162-264")
                s["modifier_name"] += int(w["right"] == "339-235")
                s["modifier_letters"] += int(w["right"] == "068-334")
        else:
            s[w["tag"]] += 1
            if w["tag"] == "make":
                s["make_after_epitaph"] += int(w["left"] == "052-334-361")
                s["make_then_069"] += int(w["right"].split("-")[0] == "069")
            if w["tag"] == "self" and w["right"] in ("052-334-341", "052-334-020"):
                s["self_record"] += 1
    return dict(sorted(s.items()))


def audit():
    hits = read(HERE / "windows.tsv")
    require(len(hits) == len(set((r["at"], r["kind"], r["tag"], r["end"]) for r in hits)), "Duplicate")
    pairs = index(read(HERE / "pairs.tsv"), "row")
    require(
        sorted(map(int, pairs)) == [238, 247, 258, 259, 260, 261, 301, 302, 309], "Wrong corrections"
    )
    for x in pairs.values():
        require(
            int(x["pdf"]) + 57 == int(x["printed"])
            and x["right_form"] != x["assigned"]
            and x["left_form"].startswith(x["assigned"]),
            "Wrong offset",
        )
    ranks = index(read(HERE / "rank.tsv"), "id")
    for r in read(HERE / "endings.tsv"):
        pred = ranks[r["id"]]
        for j, k in enumerate(("first_pair", "last_pair")):
            rank = int(pred["rank" + str(j + 1)])
            best = pred[k].split("/")
            require(
                1 <= rank <= 470 and len(set(best)) == 3 and best[0] == pred["predicted"].split("-")[j],
                "Bad rank",
            )
            target = r["printed"].split("-")[j]
            require(
                (rank <= 3 and best[rank - 1] == target) or (rank > 3 and target not in best),
                "Wrong crop",
            )
    return summary(hits)


def run(rows, out):
    rows = list(rows)
    by_pos = {(int(t["edition"]), int(t["slot"])): t["num"] for t in rows if t["doc"] == "Ling"}
    for a in read(HERE / "alignment.tsv"):
        line = int(a["ling_line"])
        seq = " ".join(by_pos[line, j] for j in range(int(a["first"]), int(a["last"]) + 1))
        require(seq == a["ling"], "Different base position " + str(a))
    tails = list(endings.contexts(rows))
    witnesses = endings.cross(tails)
    agreements = list(endings.agreement(witnesses))
    for name, table in [("suffixes", tails), ("witnesses", witnesses), ("agreement", agreements)]:
        dest = out / (name + ".tsv")
        write(dest, table)
        require(read(dest) == read(HERE / dest.name), "Check the new " + name + " results")
    hits = list(windows(rows))
    write(out / "windows.tsv", hits)
    require(read(out / "windows.tsv") == read(HERE / "windows.tsv"), "Ling reference changed")
    return dict(
        counts=audit(),
        scan=endings.reviewed(),
        endings=agreements,
        targets=[x["at"] for x in hits if x["kind"] == "modifier" and x["right"] == "162-264"],
        note="Only the frozen electronic layer. Hongyong and Han Dilie are separate comparisons.",
    )
