"""Recheck line alignment in the 2016 paper. Leave original rows and PDFs untouched."""

import hashlib
import io
import logging
import sys
import unicodedata
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import pymupdf
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from khitan.core import DATA, LOCAL, index, read, require, write
from khitan.sources import checked, selected

BASE = DATA / "studies/ling"
WORK = LOCAL / "studies/ling"


def nfc(x):
    return unicodedata.normalize("NFC", x)


def rows(pg, eps):
    groups = []
    stream = [
        (x, y, chr(u), gid, t["font"])
        for t in pg.get_texttrace()
        for u, gid, (x, y), _ in t["chars"]
        if 0 <= x < pg.rect.width
    ]
    for a in sorted(stream, key=lambda t: t[1]):
        if not groups or a[1] - groups[-1][0][1] > eps:
            groups.append([])
        groups[-1].append(a)
    for group in groups:
        yield sorted(group, key=lambda t: t[0])


@lru_cache(None)
def outlines(doc, ref):
    """Use the source project's drawing IDs for comparison only. Never extract a font to disk."""
    logging.getLogger("fontTools").setLevel(logging.ERROR)
    with TTFont(io.BytesIO(doc.extract_font(ref)[3])) as font:
        source = font.getGlyphSet()
        result = {}
        for gid, key in enumerate(font.getGlyphOrder()):
            pen = RecordingPen()
            source[key].draw(pen)
            if pen.value:
                result[gid] = hashlib.sha1(repr(pen.value).encode()).hexdigest()[:12]
    return result


def blocks(doc, pg):
    refs = {x[0] for x in pg.get_fonts() if "KhitanSmall" in x[3]}
    if not refs:
        return
    codes = outlines(doc, refs.pop())
    require(all(outlines(doc, t) == codes for t in refs), "Distinct legacy tables on the same page")

    def marked(z):
        return z[4] == "KhitanSmall" and z[3] in codes

    for group in rows(pg, 1.55):
        for j, v in enumerate(group[:-1]):
            if not marked(v) or marked(group[j + 1]):
                continue
            k = j
            while k >= 0 and marked(group[k]):
                k -= 1
            rest = "".join(
                t[2] if t[4] != "KhitanSmall" else ("■" if marked(t) else " ") for t in group[j + 1 :]
            )
            text = nfc(rest).lstrip(" -　")
            # Three transcriptions on p. 86 end in a glyph slightly to the right of the bracket origin.
            if pg.number == 28:
                text = text.replace("《ǰ", "ǰ《")
            if not text or not text[0].isalpha() or ord(text[0]) >= 1000:
                continue
            rt = tuple(codes[t[3]] for t in group[k + 1 : j + 1])
            while k >= 0 and (
                group[k][2].isspace() or group[k][4] == "KhitanSmall" and not marked(group[k])
            ):
                k -= 1
            lt = []
            while k >= 0 and marked(group[k]):
                lt.insert(0, codes[group[k][3]])
                k -= 1
            yield pg.number + 1, round(v[1]), rt, text, tuple(lt), round(v[0])


def locate(doc, records):
    options = defaultdict(list)
    for pg in doc:
        for x in blocks(doc, pg):
            options[x[0]].append(x)
    matches = {}
    names = {}
    for i, r in enumerate(records, 2):
        if r["source"] != "otake2016":
            continue
        syms = tuple(r["spelling"].split())
        target = nfc(r["form"])
        names[i] = syms
        matches[i] = []
        for item in options[int(r["page"]) - 57]:
            _, _, drawings, text, _, _ = item
            if len(drawings) != len(syms) or not text.startswith(target):
                continue
            fut = text[len(target) : len(target) + 1]
            if fut.isalpha() and ord(fut) < 1000:
                continue
            if all(not code.startswith("x") or a[:6] == code[1:] for a, code in zip(drawings, syms)):
                matches[i].append(item)
    # Resolve repeated Latin forms only when exact outlines elsewhere in the same paper agree.
    known = {}
    while True:
        before = len(known)
        for i, group in matches.items():
            syms = names[i]
            group[:] = [t for t in group if all(known.get(a, b) == b for a, b in zip(t[2], syms))]
            require(group, f"No visible match on printed page for source row {i}")
            if len({t[2] for t in group}) == 1:
                for a, b in zip(group[0][2], syms):
                    require(known.get(a, b) == b, "Incompatible shape IDs")
                    known[a] = b
        if len(known) == before:
            break
    require(
        len(matches) == 152 and all(len({t[2] for t in vs}) == 1 for vs in matches.values()),
        "Unresolved assignments",
    )
    return matches, known


def check(doc, records, pairs):
    matches, known = locate(doc, records)
    seen = {i for i, cases in matches.items() if any(c[4] for c in cases)}
    require(seen == set(map(int, pairs)), "Changed adjacent-group set")
    out = []
    for i in sorted(seen):
        r = records[i - 2]
        a = pairs[str(i)]
        two = [e for e in matches[i] if e[4]]
        require(len(two) == 1, "Ambiguous adjacent groups")
        pg, y, rt, text, lt, x = two[0]
        require(pg == int(a["pdf"]) and y == int(a["y"]) and r["page"] == a["printed"], i)
        require(r["spelling"] == a["right"] == " ".join(known[t] for t in rt), i)
        require(nfc(r["form"]) == nfc(a["assigned"]), i)
        require(text.startswith(nfc(a["left_form"] + " " + a["right_form"])), i)
        syms = a["left"].split()
        require(len(lt) == len(syms), i)
        for glyph, code in zip(lt, syms):
            # 104 is supplied by a separate comparison of the two Hongyong transcriptions.
            if i == 259 and code == "104":
                require(glyph[:6] == "70c2a6", i)
            else:
                require(known.get(glyph, "x" + glyph[:6]) == code, i)
        out.append(
            {
                "row": i,
                "pdf": pg,
                "x_last": x,
                "y": y,
                "left": " ".join(t[:6] for t in lt),
                "right": " ".join(t[:6] for t in rt),
                "after": a["right_form"],
            }
        )
    return out


def main():
    locks = index(selected("ling"), "id")
    data = read(checked(locks["forms"]))
    pairs = index(read(BASE / "pairs.tsv"), "row")
    with pymupdf.open(checked(locks["al610"])) as d:
        out = check(d, data, pairs)
    write(WORK / "pair_locations.tsv", out)
    # An opt-in, strictly local view of this edition. Do not fill unrelated incomplete forms.
    for i, p in pairs.items():
        data[int(i) - 2]["form"] = p["right_form"]
    write(WORK / "forms_local.tsv", data)
    print("Located 152 records. Verified and realigned", len(out), "adjacent-group readings.")


if __name__ == "__main__":
    main()
