"""Offline integrity, ordering, and result checks. Python standard library only."""

import csv
import hashlib
from collections import Counter
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "data" / "apparatus" / "zhun"
if not __debug__:
    raise RuntimeError("Run without -O")


def rows(n, p="."):
    with (root / p / (n + ".tsv")).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def eq(items, values):
    assert items == values, (items, values)


def audit():
    file = root / "SHA256SUMS"
    if file.is_file():
        for line in file.read_text().splitlines():
            h, name = line.split("  ", 1)
            assert hashlib.sha256((root / name).read_bytes()).hexdigest() == h, name
    F = rows("zfinal")
    W = rows("zchosen")
    M = {x["addr"]: x for x in W}
    eq(len(F), 1430)
    eq(len(W), len(M))
    eq(len(W), 1433)
    eq([q["addr"] for q in W if q["grade"] == "?"], ["15.0+", "20.0+", "34.13+"])
    eq([q["symbol"] for q in F], [q["symbol"] for q in W if q["grade"] != "?"])
    eq(sum(bool(q["image"]) for q in F), 36)
    eq(len({q["symbol"] for q in F}), 433)
    eq(len({q["symbol"] for q in F if not q["image"]}), 408)
    eq(Counter(q["grade"] for q in W), Counter(E=1320, S=74, I=36, **{"?": 3}))
    for q in F:
        v = M[q["line"] + "." + q["place"]]
        eq([q["line"], q["place"], q["symbol"]], [v["line"], v["print"], v["symbol"]])
        if not q["image"]:
            eq(int(q["symbol"], 16) - 0xE000 + 6, int(q["glyph"]))
    for j in range(1, 37):
        f = [q for q in F if int(q["line"]) == j]
        w = [q for q in W if int(q["line"]) == j]
        eq([int(q["place"]) for q in f], list(range(1, len(f) + 1)))
        eq([int(q["pos"]) for q in w], list(range(1, len(w) + 1)))
        assert all(int(a["bottom"]) <= int(b["top"]) for a, b in zip(w, w[1:]))
        assert all(
            0 <= float(t["x"]) < 1501 and 0 <= int(t["top"]) <= float(t["y"]) < int(t["bottom"]) <= 1572
            for t in w
        )
        for a, b in zip(f, f[1:]):
            if a["row"] == b["row"]:
                assert float(a["box"].split(",")[0]) < float(b["box"].split(",")[0])
    print(
        "36 lines, 1394 outline positions + 36 inline images, 1430 preserved, 3 extra positions segregated"
    )
    for k, c, n in [("", "zgaps", 995), ("2", "zgaps2", 1059)]:
        D = rows(c)
        eq(len(D), 1466)
        eq(len(set((r["line"], r["after"]) for r in D)), 1466)
        ranks = []
        for j, i in [(15, 0), (20, 0), (34, 13)]:
            d = [a for a in D if int(a["line"]) == j]
            eq(int(d[0]["after"]), i)
            ranks.append(D.index(d[0]) + 1)
        eq(ranks, [1, 9, 3 if not k else 4])
        N = rows("zskiptest" + k)
        eq(len(N), 1430)
        eq(sum(u["rank"] == "1" for u in N), n)
        eq(sum(int(u["chosen"]) == int(u["pos"]) - 1 for u in N), n)
        print(
            "gap ranks L15 L20 L34",
            ranks,
            "single deletion top1",
            n,
            "top2",
            sum(int(q["rank"]) < 3 for q in N),
        )
    J = rows("zjack")
    eq(len(J), 1320)
    eq(sum(int(a["agree"]) for a in J), 883)
    eq(sum(int(a["n"]) >= 2 for a in J), 1135)
    eq(sum(int(a["sameNext"]) for a in J), 167)
    eq(sum(int(a["sameNext"]) * int(a["agree"]) for a in J), 161)
    hits = [
        q
        for q in F
        if q["symbol"] == "E399"
        and M.get(q["line"] + "." + str(int(q["place"]) + 1), {}).get("symbol") == "E4F1"
    ]
    eq([(t["line"], t["place"]) for t in hits], [("12", "40")])
    for t, lab, n, pert in [
        ("15.0+", "12.40", 976, 44),
        ("20.0+", "22.42", 2094, 9),
        ("34.13+", "11.4", 554, 66),
    ]:
        rr = [q for q in rows("zdrop") if q["src"] == "Z" and q["addr"] == t]
        eq(rr[0]["target"], lab)
        eq(rr[0]["no"], str(n))
        a = [q for q in rows("zrob") if q["addr"] == t]
        eq(len(a), 75)
        eq(sum(int(q["old"]) == n for q in a), pert)
        print(t, "nearest", lab, "A" + str(n), "score", rr[0]["score"], "robust", pert, "/75")
    feet = rows("zfeet")
    eq(len(feet), 19)
    for t, n, v in [("2094", 6, 450), ("1472", 5, 0), ("806", 7, 0), ("0", 1, 54)]:
        w = [q for q in feet if q["old"] == t]
        eq(len(w), n)
        eq(sum(int(q["lt15"]) for q in w), v)
    eq(sum(q["stable"] == "0" for q in W), 8)
    g = rows("zchecks")
    eq(len(g), 63)
    eq(sum(q["passed"] == "1" for q in g), 42)
    s = [q for q in g if q["passed"] == "1" and q["knownInLine"]]
    eq(len(s), 31)
    assert all(q["ok"] == "1" for q in s)
    r = rows("prefix_rank")
    eq(len(r), 42)
    eq([int(v["pair"]) for v in r[:8]], [23, 26, 17, 30, 2, 38, 18, 12])
    eq([v["line"] for v in r[:8] if v["drop"] == "0"], ["15", "5"])
    eq(sum(v["drop"] == "1" for v in r[:8]), 6)
    print("All ledger checks passed. This does not determine the identity of any added sign.")


if __name__ == "__main__":
    audit()
