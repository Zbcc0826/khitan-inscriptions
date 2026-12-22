"""A grave noun immediately before the projected participant in Yelü Nu 4?"""

from collections import Counter

from .burial import A, B, N, P, T, at, normalize
from .burial import M as MOUNTAIN
from .core import DATA, read, require, write
from .query import contiguous

HERE = DATA / "studies" / "nu"
TITLES = ("071-154", "180-140", "150-235-169-154", "241-033-222-140")
GRAVE = "133-018"
DIRECTION = ("001", "364")
OTHER = "251-084"
TARGETS = (A, B, T)
LEFT = {**dict.fromkeys(N, "N"), **dict.fromkeys(TITLES, "title"), GRAVE: "M", OTHER: "M2"}
GLOSSES = {A: "A", B: "B", T: "T"}


def survey(rows):
    """Retain each distinct occurrence even if the same row serves several comparisons."""
    for segment in contiguous((normalize(r) for r in rows), across=True):
        text = [r["num"] for r in segment]
        for i, s in enumerate(text):
            if s not in TARGETS and s not in (*TITLES, GRAVE, OTHER, *DIRECTION):
                continue
            left = text[i - 1] if i else ""
            right = text[i + 1] if i + 1 < len(text) else ""
            if s in TARGETS:
                kind = GLOSSES[s]
            elif s in TITLES:
                kind = "title"
            elif s in DIRECTION:
                kind = "direction"
            else:
                kind = LEFT[s]
            forward = text[i + 1 : i + 5]
            back = text[max(0, i - 5) : i]

            def distance(matches, span):
                return " ".join(str(j) for j, w in enumerate(span, 1) if matches(w))

            end = text[i + 1 : i + 41]
            yield dict(
                at=at(segment[i]),
                kind=kind,
                code=s,
                left=left,
                right=right,
                left_class=LEFT.get(left, "other"),
                n_right=len(forward),
                n_left=len(back),
                prior_mountain=distance(lambda w: w in MOUNTAIN, back[::-1]),
                next_mountain=distance(lambda w: w in MOUNTAIN, forward),
                next_direction=distance(lambda w: w in DIRECTION, forward),
                next_grave=distance(
                    lambda w: w.split("-")[:2] in (GRAVE.split("-"), OTHER.split("-")), forward
                ),
                close=distance(
                    lambda w: w.split("-")[:3] == ["186", "149", "051"], text[i + 1 : i + 23]
                ),
                n40=len(end),
                close40=distance(lambda w: w.split("-")[:3] == ["186", "149", "051"], end),
                unclear4=sum("□" in w or "※" in w for w in forward),
            )


def summaries(records):
    def stats(seq):
        return dict(
            n=len(seq),
            after_N=sum(r["left_class"] == "N" for r in seq),
            after_title=sum(r["left_class"] == "title" for r in seq),
            after_grave=sum(r["left_class"] in ("M", "M2") for r in seq),
            next_mountain4=sum(bool(r["next_mountain"]) for r in seq),
            next_direction4=sum(bool(r["next_direction"]) for r in seq),
            prior_mountain5=sum(bool(r["prior_mountain"]) for r in seq),
            next_grave4=sum(bool(r["next_grave"]) for r in seq),
            next_P=sum(r["right"] == P for r in seq),
            close22=sum(bool(r["close"]) for r in seq),
            reaches40=sum(int(r["n40"]) == 40 for r in seq),
            thresholds={
                str(k): sum(any(int(t) <= k for t in r["close40"].split()) for r in seq)
                for k in (10, 15, 20, 22, 23, 30, 40)
            },
        )

    results = {}
    for k in ("A", "B", "T"):
        vs = [r for r in records if r["kind"] == k]
        results[k] = stats(vs)
        results[k + "_without_N"] = stats([r for r in vs if r["left_class"] != "N"])
    results["titles"] = dict(Counter(r["code"] for r in records if r["kind"] == "title"))
    results["north_south"] = dict(
        Counter(r["code"] for r in records if r["kind"] == "direction" and r["right"] == "131-236")
    )
    return results


def run(rows, out):
    records = list(survey(rows))
    result = summaries(records)
    write(out / "frames.tsv", records)
    require(read(out / "frames.tsv") == read(HERE / "frames.tsv"), "Nu comparison set changed")
    return result
