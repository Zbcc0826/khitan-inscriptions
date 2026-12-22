"""Compare selected crops to four sign inventories. Never write a proposed result back to a text."""

import sys
from argparse import ArgumentParser
from contextlib import ExitStack
from itertools import product
from pathlib import Path

import numpy as np
import pymupdf
from kss_train import idx, mkfonts
from nu_check import features, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from khitan.core import LOCAL, index, read, require, write
from khitan.database import load_layer
from khitan.gather import HERE
from khitan.sources import checked, selected


def regions(t):
    """Perturb the whole window by 0.6 points and the vertical split independently by 0.5."""
    a, b, c, d = map(float, t["rect"].split(","))
    for dx, dy in product((-0.6, 0, 0.6), repeat=2):
        if not t["split"]:
            yield [(a + dx, b + dy, c + dx, d + dy)]
        else:
            for ds in (-0.5, 0, 0.5):
                s = float(t["split"]) + ds
                yield [(a + dx, b + dy, s, d + dy), (s, b + dy, c + dx, d + dy)]


def run():
    fonts = [features(x) for x in mkfonts()]
    signs = {v: k for k, v in idx.items()}
    require(len(signs) == 470, "sign set")
    vocab = sorted(
        {r["num"] for r in load_layer("extended") if r["ok"] == "1" and r["num"].count("-") == 1}
    )
    ij = np.array([[idx[k] for k in w.split("-")] for w in vocab])
    locks = index(selected("gather"), "id")
    pieces = read(HERE / "pieces.tsv")
    out = []
    with ExitStack() as stack:
        books = {
            ref: stack.enter_context(pymupdf.open(checked(locks[ref])))
            for ref in {r["ref"] for r in pieces}
        }
        for r in pieces:
            if r["code"].count("-") > 1:
                continue
            page = books[r["ref"]][int(r["page"]) - 1]
            trials = list(regions(r))
            n = len(trials[0])
            q = features([patch(page, p) for t in trials for p in t])
            a = np.stack([sum(0.5 * u @ v.T for u, v in zip(q, s)) for s in fonts])
            s = (0.81 * a.max(0) + 0.19 * a.mean(0)).reshape(len(trials), n, -1)
            avg = s.mean(0)
            pos = []
            for j, k in enumerate(r["code"].split("-")):
                ranks = list((-avg[j]).argsort(kind="stable"))
                pos.append((signs[ranks[0]], ranks.index(idx[k]) + 1))
            if n == 2:
                names = vocab
                scores = s[:, 0, ij[:, 0]] + s[:, 1, ij[:, 1]]
            else:
                names = [signs[j] for j in range(len(signs))]
                scores = s[:, 0, :]
            code = r["code"]
            require(code in names, code)
            i = names.index(code)
            order = list((-scores.mean(0)).argsort(kind="stable"))
            rank = order.index(i) + 1
            wins = int((scores.argmax(1) == i).sum())
            u = (
                names.index("065-220" if code == "057-220" else "057-220")
                if code in {"057-220", "065-220"}
                else None
            )
            out.append(
                dict(
                    id=r["id"],
                    check=code,
                    first=names[order[0]],
                    second=names[order[1]],
                    third=names[order[2]],
                    rank=rank,
                    vocab=len(names),
                    wins=wins,
                    trials=len(trials),
                    left=pos[0][0],
                    rank_left=pos[0][1],
                    right=pos[1][0] if n == 2 else "",
                    rank_right=pos[1][1] if n == 2 else "",
                    alternate=names[u] if u is not None else "",
                    rank_alt=order.index(u) + 1 if u is not None else "",
                    beats_alt=int((scores[:, i] > scores[:, u]).sum()) if u is not None else "",
                )
            )
    return out


if __name__ == "__main__":
    ArgumentParser(description=__doc__).parse_args()
    rows = run()
    dest = LOCAL / "gather" / "rankings.tsv"
    write(dest, rows)
    for z in rows:
        print(
            z["id"],
            z["check"],
            z["first"],
            z["rank"],
            z["wins"],
            z["rank_left"],
            z["rank_right"],
            z["rank_alt"],
            z["beats_alt"],
        )
    require(
        read(dest) == read(HERE / "rankings.tsv"),
        "results differ, compare local/gather/rankings.tsv with published table",
    )
