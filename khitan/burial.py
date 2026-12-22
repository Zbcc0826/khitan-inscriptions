"""Burial contexts. Count literal blocks, keeping the two initials and the permutation apart."""

from collections import Counter

from .core import DATA, read, require, sha, write
from .query import contiguous

HERE = DATA / "studies" / "burial"
N = ("082.1-172-236", "081-172-236")
A, B, T = "189-098-151", "139-098-151", "139-151-098"
P = "151-069-311-222"
M = ("006-140", "006-205")
V = {A: "A", B: "B", T: "T"}
DISTRIBUTION = ("NV", "N_only", "V_only")


def normalize(row):
    """Allow both database rows and a frozen layer. Never discard illegible slots."""
    return dict(
        row,
        line=int(row["line"]),
        slot=int(row["slot"]),
        edition=int(row["edition"]),
        scope=row.get("scope", "reference"),
    )


def at(row):
    return f"{row['doc']} {row['edition']}.{row['slot']}"


def classify(rows):
    """Each V has one entry. Each unpaired N is also reported. P and damaged lookalikes are separate."""
    for span in contiguous((normalize(r) for r in rows), across=True):
        seq = [r["num"] for r in span]
        size = len(seq)
        for i, code in enumerate(seq):
            left = seq[i - 1] if i else ""
            right = seq[i + 1] if i + 1 < size else ""
            if code in V:
                nv = left in N
                start, ref = (i - 1 if nv else i), i
                kind = "NV" if nv else "V_only"
            elif code in N and right not in V:
                # Same offsets from N as in NV. A following gap still occupies its slot.
                start, ref, kind = i, i + 1, "N_only"
            else:
                continue
            zones = range(ref + 2, min(ref + 5, size))
            found = [j for j in zones if seq[j] in M]
            end = min(size, ref + 23)
            after = (found[0] if found else ref) + 1
            near = [j for j in range(after, end) if seq[j].split("-")[:3] == ["186", "149", "051"]]
            any_m = [j for j in range(max(0, start - 6), end) if seq[j] in M]
            c = span[start]
            yield dict(
                at=at(c),
                v_at=at(span[ref]) if code in V else "",
                group=c.get("work", c.get("holdout", "")),
                kind=kind,
                prev=seq[start - 1] if start > 0 else "",
                n=seq[start] if kind != "V_only" else "",
                v=seq[ref] if ref < size else "",
                form=V.get(code, ""),
                after=seq[ref + 1] if ref + 1 < size else "",
                mountain=seq[found[0]] if found else "",
                offset=found[0] - ref if found else "",
                where=at(span[found[0]]) if found else "",
                close=at(span[near[0]]) if near else "",
                close_offset=near[0] - ref if near else "",
                close_form=seq[near[0]] if near else "",
                local_m=" ".join(f"{j - ref:+d}" for j in any_m),
                missing_near=sum("□" in seq[j] or "※" in seq[j] for j in zones),
                near_slots=len(zones),
                follow_slots=max(0, end - ref - 1),
            )


def masked(rows):
    """Closed vocabulary diagnostic only. Not a probability of restoration."""
    ct = Counter(r["num"] for r in rows if str(r["ok"]) == "1")
    samples = {
        "151-?-311-222": lambda xs: len(xs) == 4 and xs[0] == "151" and xs[2:] == ["311", "222"],
        "151-?-311-?": lambda xs: len(xs) == 4 and xs[0] == "151" and xs[2] == "311",
        "151-?-?-222": lambda xs: len(xs) == 4 and xs[0] == "151" and xs[3] == "222",
        "?-?-311-222": lambda xs: len(xs) == 4 and xs[-2:] == ["311", "222"],
        "151-?-?-?": lambda xs: len(xs) == 4 and xs[0] == "151",
        "*-311-222": lambda xs: xs[-2:] == ["311", "222"],
    }
    result = {}
    for tag, test in samples.items():
        pool = {code: n for code, n in ct.items() if test(code.split("-"))}
        result[tag] = dict(
            types=len(pool),
            tokens=sum(pool.values()),
            unique=next(iter(pool)) if len(pool) == 1 else "",
        )
    return result


def summary(rows):
    cases = list(classify(rows))
    result = {}
    for name, keep in (
        ("literal", lambda r: r["form"] != "T"),
        ("with_T", lambda r: True),
        ("only_082", lambda r: r["form"] != "T" and r["n"] != N[1]),
    ):
        result[name] = {}
        for k in DISTRIBUTION:
            sub = [r for r in cases if keep(r) and r["kind"] == k]
            result[name][k] = dict(
                total=len(sub),
                near=sum(bool(r["mountain"]) for r in sub),
                near_and_close=sum(bool(r["close"] and r["mountain"]) for r in sub),
                complete_window=sum(r["near_slots"] == 3 and not r["missing_near"] for r in sub),
            )
    result["n"] = dict(Counter(r["num"] for r in rows if r["num"] in (*N, *M, *V, P)))
    result["bp"] = [r["v_at"] for r in cases if r["v"] == B and r["after"] == P]
    result["mask"] = masked(rows)
    return cases, result


def sensitivity(cases):
    """Merge only documented related windows for these two finite lists, never a new corpus."""
    related = {(r["set"], r["key"]): r["cluster"] for r in read(HERE / "related.tsv")}

    def count(seq, name):
        by_family = {}
        for key, near, both in seq:
            group = related.get((name, key), key)
            outcome = (bool(near), bool(both))
            require(
                group not in by_family or by_family[group] == outcome,
                f"Mixed outcomes inside {group}. Report separately.",
            )
            by_family[group] = outcome
        return dict(
            groups=len(by_family),
            near=sum(x for x, _ in by_family.values()),
            near_and_follow=sum(y for _, y in by_family.values()),
        )

    def article(keep_t):
        return count(
            (
                (r["at"], r["mountain"], r["mountain"] and r["close"])
                for r in cases
                if r["kind"] == "NV" and (keep_t or r["form"] != "T")
            ),
            "reference",
        )

    external = read(HERE / "external.tsv")
    return dict(
        literal=article(False),
        with_T=article(True),
        external=count(
            ((r["item"], r["near"] in M, r["near"] in M and r["follow"] == "yes") for r in external),
            "external",
        ),
    )


def run(rows, out):
    cases, result = summary(rows)
    require(
        result["literal"]["NV"]["near"] == 5 and result["with_T"]["NV"]["near"] == 6,
        "unexpected burial counts",
    )
    require(result["bp"] == ["Gu 16.8"], "unexpected BP location")
    require(
        sha(HERE / "prediction.md")
        == "d014d1723d792be3a66876b17905ae70fa3f2b09393de9df3d45ede858bb0cb2",
        "prediction text changed",
    )
    result["related_groups"] = sensitivity(cases)
    write(out / "reference.tsv", cases)
    require(read(out / "reference.tsv") == read(HERE / "reference.tsv"), "reference windows changed")
    return result
