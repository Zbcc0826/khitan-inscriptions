"""Concordance, bibliographic queries and contextual counts. Read-only."""

import re
from collections import Counter, defaultdict

from .core import LARGE_ID, from_num, number, require, signs


def collect(con, sql, args=()):
    return [dict(r) for r in con.execute(sql, args)]


def catalog(con, text="", script=None):
    columns = ["id", "title", "script", "aliases", "place", "kind", "year", "biblio", "docs"]
    s = text.casefold()
    return [
        {k: r[k] for k in ("id", "script", "title", "year", "image", "printed", "docs", "gaps")}
        for r in con.execute("SELECT * FROM items ORDER BY id")
        if (not script or r["script"] == script) and any(s in r[n].casefold() for n in columns)
    ]


def item(con, key):
    found = collect(con, "SELECT * FROM items WHERE id=?", (key,))
    require(found, f"unknown catalog id: {key}")
    return dict(
        item=found[0],
        sources=collect(con, "SELECT * FROM bibliography WHERE item=?", (key,)),
        images=collect(con, "SELECT * FROM images WHERE key=?", (key,)),
        relations=collect(con, "SELECT * FROM relations WHERE a=? OR b=?", (key, key)),
    )


def evidence(con, doc, line, slot):
    loc = (doc, str(line), str(slot))
    result = {}
    for t in ("cells", "changes", "printed_positions", "pair_audit", "wu_positions"):
        rows = collect(con, f"SELECT * FROM {t} WHERE doc=? AND line=? AND slot=?", loc)
        if rows:
            result[t] = rows
    if doc == "Ye":
        result["ye_positions"] = collect(
            con, "SELECT * FROM ye_positions WHERE line=? AND slot=?", loc[1:]
        )
    if doc == "Zhun":
        result["zchosen"] = collect(con, "SELECT * FROM zchosen WHERE line=? AND pos=?", loc[1:])
        if result["zchosen"]:
            chosen = result["zchosen"][0]
            result["zfinal"] = collect(
                con, "SELECT * FROM zfinal WHERE line=? AND place=?", (str(line), chosen["print"])
            )
            result["zrefs"] = collect(con, "SELECT * FROM zrefs WHERE id=?", ("A" + chosen["old"],))
    require(any(result.values()), "no evidence in this build, check doc/line/slot and corpus layer")
    refs = {r["ref"] for r in result.get("changes", [])}
    refs.update(r["edition"] for r in result.get("pair_audit", []))
    if "printed_positions" in result:
        refs.add("al116")
    refs.update(
        r["base_edition"] for r in con.execute("SELECT base_edition FROM documents WHERE doc=?", (doc,))
    )
    if doc == "Zhun":
        refs.add("WuZhun")
    result["references"] = [
        dict(r)
        for key in sorted(refs)
        for r in con.execute("SELECT id,title,url,sha256 FROM sources WHERE id=?", (key,))
    ]
    return result


def corpus(con, script, scope="reference", doc=None):
    opts = {
        "reference": ("reference",),
        "added": ("excerpt", "full"),
        "combined": ("reference", "excerpt", "full"),
        "example": ("example",),
    }
    values = opts[scope]
    where = "script=? AND scope IN (" + ",".join("?" for _ in values) + ")"
    args = [script, *values]
    if doc:
        where += " AND doc=?"
        args.append(doc)
    rows = collect(con, "SELECT * FROM corpus WHERE " + where + " ORDER BY doc,line,slot", args)
    require(rows, "No matching data. Check --script, --scope, --doc and the build options.")
    return rows


def contiguous(rows, across=False):
    """Do not bridge a gap in coordinates, a different edition, or another item."""
    last = None
    buf = []
    for row in rows:
        if last:
            same_line = row["line"] == last["line"] and row["slot"] == last["slot"] + 1
            next_line = (
                across
                and row["edition"] == last["edition"] + 1
                and row["slot"] == 1
                and row["scope"] not in ("excerpt", "example")
            )
            if row["doc"] != last["doc"] or not (same_line or next_line):
                yield buf
                buf = []
        buf.append(row)
        last = row
    if buf:
        yield buf


def pattern(script, block):
    if script == "large":
        require(block == "?" or LARGE_ID.fullmatch(block), "one large-script identifier per position")
        return [block]
    if block.startswith("U+"):
        require(re.fullmatch(r"U\+[0-9a-fA-F]{4,6}", block), "expected U+18C8C")
        val = int(block[2:], 16)
        require(val <= 0x10FFFF, "bad code point")
        return [number(chr(val))]
    if all(ch in signs() or ch == "?" for ch in block):
        return [signs()[ch] if ch != "?" else "?" for ch in block]
    return [number(from_num(n)) if n != "?" else n for n in block.split("-")]


def concordance(rows, script, text, across=False, window=2, uncertain=False):
    pat = [pattern(script, s) for s in text.split()]
    require(pat and 0 <= window <= 100, "empty query or invalid window")
    size = len(pat)

    def match(r, p):
        if script == "large" and not r["ok"] and not uncertain and p != ["□"]:
            return False
        seq = r["num"].split("-")
        return len(seq) == len(p) and all(a == "?" or a == b for a, b in zip(p, seq))

    def render(rs):
        return " ".join(x["num"] for x in rs)

    results = []
    for line in contiguous(rows, across):
        for i in range(len(line) - size + 1):
            span = line[i : i + size]
            if not all(match(r, p) for r, p in zip(span, pat)):
                continue
            a, b = span[0], span[-1]
            results.append(
                dict(
                    doc=a["doc"],
                    group=a["holdout"],
                    item=a["item"],
                    scope=a["scope"],
                    at=f"{a['line']}.{a['slot']}",
                    end=f"{b['line']}.{b['slot']}",
                    edition_line=a["edition"],
                    left=render(line[max(0, i - window) : i]),
                    hit=render(span),
                    right=render(line[i + size : i + size + window]),
                    status=[x["status"] for x in span],
                    locator=a["locator"],
                )
            )
    return results


def frequency(rows, width=1, across=False):
    require(1 <= width <= 12, "width must be 1..12")
    hits = Counter()
    groups = defaultdict(set)
    example = {}
    for sequence in contiguous(rows, across):
        for i in range(len(sequence) - width + 1):
            z = sequence[i : i + width]
            if any(not t["ok"] for t in z):
                continue
            first = z[0]
            key = " ".join(t["num"] for t in z)
            hits[key] += 1
            example.setdefault(key, f"{first['doc']} {first['line']}.{first['slot']}")
            groups[key].add(first["holdout"])
    return [
        dict(form=key, n=n, groups=len(groups[key]), example=example[key])
        for key, n in hits.most_common()
    ]
