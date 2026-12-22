"""Audit the two searches and render nearby evidence. Read-only for all original PDFs."""

import json
import math
import sys
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import ExitStack
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from khitan.core import LOCAL, index, read, require, write
from khitan.gather import HERE, audit
from khitan.sources import checked, selected

OUT = LOCAL / "gather"
SIZES = [312, 419, 555, 720, 936, 1216, 1552, 1860]


def forms(preset):
    return "discovery_" if preset == "discovery" else ""


def configure(preset):
    import kss_finder as f

    rows = read(HERE / (forms(preset) + "classes.tsv"))
    require([int(r["label"]) for r in rows] == list(range(60)), "labels")
    f.K = len(rows)
    f.CLASS = [r["codes"] for r in rows]
    return f


def train(preset):
    f = configure(preset)
    import kss_train as t

    t.K = f.K
    t.marks = f.CLASS
    t.idx["215"] = t.idx["x460"]
    labels = {spell: i for i, group in enumerate(t.marks) for spell in group.split()}
    t.label = lambda code: labels.get(code, 0)
    t.train(3900 if preset == "discovery" else 3100, "gather_" + preset)


def neighbours(rows, first=1, second=2, threshold=1.5):
    """A retrieval cue, not proof of adjacency. Keep horizontal false positives."""
    by = defaultdict(list)
    for r in rows:
        if r[2] in (first, second) and r[3] >= threshold:
            by[(r[0], r[1])].append(r)
    found = []
    for key, lst in by.items():
        for x in lst:
            if x[2] != first:
                continue
            for y in lst:
                if y[2] != second or not 0.56 < x[6] / y[6] < 1.88:
                    continue
                w = (x[6] + y[6]) / 2
                dx = (y[4] - x[4]) / w
                dy = (y[5] - x[5]) / w
                if abs(dx) < 0.52 and 0.42 < dy < 2.35:
                    ori = "v"
                elif abs(dy) < 0.54 and 0.65 < dx < 2.47:
                    ori = "h"
                else:
                    continue
                found.append((x[3] + y[3], x, y, ori))
    return [
        dict(
            ref=x[0],
            page=x[1],
            direction=o,
            x1=x[4],
            y1=x[5],
            s1=x[3],
            size1=x[6],
            x2=y[4],
            y2=y[5],
            s2=y[3],
            size2=y[6],
        )
        for v, x, y, o in sorted(found, reverse=True)
    ]


def regions():
    views = index(read(HERE / "locations.tsv"), "id")
    return [
        dict(z, ref=views[z["view"]]["ref"], page=int(views[z["view"]]["page"]))
        for z in read(HERE / "anchors.tsv")
    ]


def score(rows):
    by = defaultdict(list)
    for r in rows:
        by[r[0], r[1], r[2]].append(r)
    out = []
    for q in regions():
        for k in map(int, q["labels"].split()):
            hits = [
                r
                for r in by[q["ref"], q["page"], k]
                if math.hypot(r[4] - float(q["x"]), r[5] - float(q["y"])) <= float(q["r"])
            ]
            hero = max(hits, key=lambda r: r[3]) if hits else [""] * 7
            out.append(dict(id=q["id"], label=k, score=hero[3], x=hero[4], y=hero[5], size=hero[6]))
    return out


def render(books):
    import pymupdf

    OUT.mkdir(parents=True, exist_ok=True)
    rows = read(HERE / "locations.tsv")
    for r in rows:
        page = books(r["ref"])[int(r["page"]) - 1]
        region = pymupdf.Rect(*map(float, r["rect"].split(",")))
        require(page.rect.contains(region) and r["id"].isalnum(), r["id"])
        k = min(12, 1240 / max(region.width, region.height))
        page.get_pixmap(clip=region, matrix=pymupdf.Matrix(k, k), colorspace=pymupdf.csGRAY).save(
            OUT / (r["id"] + ".png")
        )
    return len(rows)


def run(args):
    g = args.model
    result = audit()
    if args.train:
        train(g)
    if not (args.render or args.mode or args.pdf):
        return result
    import pymupdf

    locked = index(selected("gather-scan"), "id")
    with ExitStack() as stack:
        opened = {}

        def book(n):
            if n not in opened:
                opened[n] = stack.enter_context(pymupdf.open(checked(locked[n])))
            return opened[n]

        if args.render:
            result["rendered"] = render(book)
        if not (args.mode or args.pdf):
            return result
        f = configure(g)
        w = (
            (LOCAL / "finder" / ("gather_" + g + ".tsv"))
            if args.trained
            else HERE / (forms(g) + "weights.tsv")
        )
        model = f.load_model(w)
        todo = read(HERE / ("pages.tsv" if g == "discovery" else "recheck.tsv"))
        if args.pdf:
            doc = stack.enter_context(pymupdf.open(args.pdf))
            require(1 <= args.first <= len(doc), "first page")
            end = args.last or len(doc)
            require(args.first <= end <= len(doc), "last page")
            opened["input"] = doc
            plan = [("input", i, SIZES) for i in range(args.first, end + 1)]
        else:
            targets = {(r["ref"], r["page"]) for r in regions()}
            plan = [
                (r["ref"], int(r["page"]), f.widths(r["widths"]))
                for r in todo
                if args.mode == "full" or (r["ref"], int(r["page"])) in targets
            ]
            require(targets.issubset({(n, p) for n, p, s in plan}), "missing anchor page")
        rec = []
        with f.torch.no_grad():
            for i, (n, p, sizes) in enumerate(plan, 1):
                rec.extend(f.single(book(n), n, p, model, sizes))
                if i % 50 == 0:
                    print(f"{i}/{len(plan)}", file=sys.stderr, flush=True)
        dest = OUT / ("input" if args.pdf else args.mode) / (g + ("_local" if args.trained else ""))
        write(dest / "detections.tsv", [dict(zip(f.REPORT_FIELDS, r)) for r in rec], f.REPORT_FIELDS)
        result["pages"] = len(plan)
        result["detections"] = len(rec)
        result["pairs"] = {}
        for tag, label, threshold in (("DW", 1, 1.5), ("QW", 6, 1.0)):
            if label == 6 and g == "discovery":
                continue
            seq = neighbours(rec, label, 2, threshold)
            write(
                dest / (tag + ".tsv"),
                seq,
                ("ref", "page", "direction", "x1", "y1", "s1", "size1", "x2", "y2", "s2", "size2"),
            )
            result["pairs"][tag] = Counter(x["direction"] for x in seq)
        if not args.pdf and g == "recheck":
            values = score(rec)
            write(dest / "scores.tsv", values)
            frozen = read(HERE / "scores.tsv")
            require(
                [(r["id"], r["label"]) for r in frozen] == [(r["id"], str(r["label"])) for r in values],
                "ids",
            )
            result["differences_over_0.02"] = [
                a["id"] + "." + a["label"]
                for a, b in zip(frozen, values)
                if (a["score"] == "") != (b["score"] == "")
                or (
                    a["score"] != ""
                    and b["score"] != ""
                    and abs(float(a["score"]) - float(b["score"])) > 0.02
                )
            ]
    return result


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--render", action="store_true")
    p.add_argument("--model", choices=["discovery", "recheck"], default="recheck")
    p.add_argument("--mode", choices=["anchors", "full"])
    p.add_argument("--train", action="store_true")
    p.add_argument(
        "--trained",
        action="store_true",
        help="use local retraining rather than published numeric weights",
    )
    p.add_argument(
        "--pdf",
        type=Path,
        help="an additional upright PDF to search, independent from the reference scans",
    )
    p.add_argument("--first", type=int, default=1)
    p.add_argument("--last", type=int)
    print(json.dumps(run(p.parse_args()), ensure_ascii=False))
