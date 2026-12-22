"""Locate the Qinghemen small-script rows in the 2024 PDF using its legacy font and typesetting marks."""

import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pymupdf
from ling_align import BASE, WORK, rows

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from khitan.core import index, read, require, write
from khitan.sources import checked, selected


def slot(c):
    a, b = c.encode("euc_jp")
    return str((a - 176) * 94 + b - 160)


def extract(doc):
    line = 0
    tally = Counter()
    for pg in range(24, 33):
        p = doc[pg - 1]
        boxes = p.get_drawings()
        bars = [
            e["rect"]
            for e in boxes
            if e["fill"] and e["fill"][0] == 0 and e["rect"].height < 0.8 and e["rect"].width > 4
        ]
        light = [e["rect"] for e in boxes if e["fill"] and 0 < e["fill"][0] < 1]
        sizes = {(x, y): t["size"] for t in p.get_texttrace() for u, g, (x, y), z in t["chars"]}
        for row in rows(p, 0.86):
            text = "".join(t[2] for t in row)
            if pg == 32 and "註解" in text:
                break
            mark = re.search(r"\[(\d\d)\]", text)
            if mark:
                line = int(mark[1])
                tally[line] += 0
            elif not any(t[4] == "KhitanSmall" and t[2] != " " for t in row):
                continue
            gr = []
            for x, y, c, _, font in [*row, (0, 0, " ", 0, "")]:
                if (font == "KhitanSmall" and not c.isspace()) or c in "□/":
                    size = sizes[x, y]
                    cx, cy = x + 0.5 * size, y - 0.35 * size
                    deltas = [(a.y0 + a.y1) / 2 - cy for a in bars if a.x0 <= cx <= a.x1]
                    framed = any(-7.6 < u < -4.5 for u in deltas) and any(4.5 < u < 7.6 for u in deltas)
                    gray = any(a.x0 <= cx < a.x1 and a.y0 <= cy < a.y1 for a in light)
                    status = (
                        "slash"
                        if c == "/"
                        else ("partial" if gray else "gap")
                        if c == "□"
                        else "supplied"
                        if framed
                        else "shaded"
                        if gray
                        else "type"
                    )
                    gr.append((c if c in "□/" else slot(c), status, x, y))
                elif gr:
                    tally[line] += 1
                    yield dict(
                        line=line,
                        slot=tally[line],
                        pdf=pg,
                        x=round(gr[0][2]),
                        y=round(gr[0][3]),
                        font_slots="-".join(z[0] for z in gr),
                        state=" ".join(z[1] for z in gr),
                    )
                    gr = []
    require(
        sorted(tally) == list(range(1, 34)) and tally[32] == 0, "Missing line label or unexpected text"
    )


def main():
    locks = index(selected("ling"), "id")
    anchors = read(BASE / "alignment.tsv")
    with pymupdf.open(checked(locks["OS39"])) as doc:
        data = list(extract(doc))
    positions = {(v["line"], v["slot"]): v for v in data}
    matched = defaultdict(set)
    for a in anchors:
        r = positions[int(a["line"]), int(a["slot"])]
        require(all(str(r[k]) == a[k] for k in ("pdf", "x", "y", "font_slots")), a)
        require(set(r["state"].split()) == {"type"}, "Anchor includes an emendation or omission")
        for t, u in zip(r["font_slots"].split("-"), a["proposal"].split("-"), strict=True):
            matched[t].add(u)
    require(all(len(v) == 1 for v in matched.values()), "Conflicting local proposals")
    for row in data:
        row["partial_map"] = "-".join(
            next(iter(matched[s])) if s in matched else s if s in ("□", "/") else "?"
            for s in row["font_slots"].split("-")
        )
    tally = Counter(v for r in data for v in r["state"].split())
    require(
        tally == dict(type=1388, shaded=1, supplied=39, gap=11, partial=10, slash=1)
        and len(data) == 599,
        "Different edition",
    )
    write(WORK / "legacy.tsv", data)
    print(len(data), "groups,", len(anchors), "anchors,", len(matched), "identified slots", dict(tally))


if __name__ == "__main__":
    main()
