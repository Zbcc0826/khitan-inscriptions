"""Predict whether one visual sign is printed as a separate block, from nearby ink only."""

import math
import random
import sys
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
import pymupdf as fitz
import torch
import torch.nn as nn

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kss_finder import pagearr
from kss_tiles import devset, held, trainset
from kss_train import idx as SIGNLIST
from kss_train import save

from khitan.core import DATA, LOCAL, read, require, write
from khitan.database import load_layer
from khitan.sources import checked, selected

OUT = LOCAL / "block"
BASE = DATA / "studies/block"
TILES = LOCAL / "tiles"
WORDS = ("025", "026", "119", "262", "280")
SEED = 22071
SIDE = 44


def net():
    def layer(i, j, s=1):
        return nn.Sequential(nn.Conv2d(i, j, 3, s, bias=False), nn.BatchNorm2d(j), nn.SiLU())

    return nn.Sequential(
        layer(1, 12, 2),
        layer(12, 16, 2),
        layer(16, 24),
        layer(24, 24, 2),
        nn.Flatten(),
        nn.Linear(24 * 3 * 3, 1),
    )


def load(file):
    m = net()
    state = m.state_dict()
    vals = {k: [] for k in state}
    for r in read(file):
        k = r["key"]
        require(k in state and int(r["offset"]) == len(vals[k]), "Invalid parameter or offset")
        vals[k].extend(map(int if state[k].dtype == torch.long else float, r["values"].split()))
    for k, t in state.items():
        require(len(vals[k]) == t.numel(), "Invalid tensor length")
        q = torch.tensor(vals[k], dtype=t.dtype).view(t.shape)
        require(torch.isfinite(q).all().item(), "Non-finite value")
        state[k] = q
    m.load_state_dict(state)
    return m.eval().to(memory_format=torch.channels_last)


def primary():
    return checked(next(x for x in selected("gather") if x["id"] == "al116"))


def labels(names):
    pages = defaultdict(list)
    for r in load_layer("extended"):
        if r["doc"] not in names or not r["box"] or r["ok"] != "1":
            continue
        p, x, y, u, v = map(int, r["box"].split(","))
        pages[p].append((r["doc"], r["edition"], r["slot"], r["num"], x, y, u, v))
    return pages


def window(a, x, y, b, angle=0):
    # A 4.4 x 4.4 neighbourhood in units of the sign size estimated by tiles_scan.
    c = (SIDE - 1) * 0.5
    sc = b / 10
    co, si = math.cos(angle) * sc, math.sin(angle) * sc
    transform = np.float32([[co, -si, x - (co - si) * c], [si, co, y - (co + si) * c]])
    return cv2.warpAffine(a, transform, (SIDE, SIDE), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)


def tensor(images):
    t = torch.from_numpy(np.stack(images)).float()[:, None] / 160.0
    t[:, :, 19:25, 19:25] = 0.0
    return t


def samples():
    groups = [[], []]
    total = 0
    with fitz.open(primary()) as book:
        for pg, rows in sorted(labels(trainset).items()):
            a = pagearr(book[pg - 1], 1)
            for doc, line, slot, w, x, y, u, v in rows:
                n = len(w.split("-"))
                total += 1
                # Use nominal cell centers, not a script-dependent mask around each symbol.
                for i in range(n):
                    single = n % 2 and i == n - 1
                    cx = (x + u) / 2 if single else x + (i % 2 + 0.5) * (u - x) / 2
                    cy = y + (i // 2 + 0.5) * (v - y) / math.ceil(n / 2)
                    b = (u - x) * (0.57 if n == 1 else 0.48)
                    # Retain the original neighbours with room for augmentation.
                    lo = max(0, int(cx - 4 * b))
                    top = max(0, int(cy - 4 * b))
                    groups[int(n == 1)].append(
                        (a[top : int(cy + 4 * b), lo : int(cx + 4 * b)].copy(), cx - lo, cy - top, b)
                    )
    print(total, "blocks", len(groups[1]), "singleton centers", len(groups[0]), "parts", flush=True)
    require(total == 4271, "Unexpected training set")
    return groups


def draw(r, banks):
    y = r.getrandbits(1)
    a, x, z, b = r.choice(banks[y])
    size = b * r.uniform(0.72, 1.18)
    t = window(
        a, x + r.uniform(-0.12, 0.12) * b, z + r.uniform(-0.12, 0.12) * b, size, r.uniform(-0.08, 0.08)
    )
    if r.random() < 0.5:
        t = t[:, ::-1].copy()
    if r.random() < 0.5:
        t = t[::-1, :].copy()
    if r.random() < 0.6:
        t = cv2.GaussianBlur(t, (3, 3), r.uniform(0.4, 1))
    return t, y


def train(steps=1600):
    OUT.mkdir(exist_ok=True, parents=True)
    torch.manual_seed(SEED)
    r = random.Random(SEED)
    banks = samples()
    m = net().to(memory_format=torch.channels_last)
    opt = torch.optim.AdamW(m.parameters(), lr=0.003)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, 0.005, total_steps=steps, pct_start=0.1)
    loss_fn = nn.BCEWithLogitsLoss()
    counts = []
    for step in range(1, steps + 1):
        im, truth = zip(*(draw(r, banks) for _ in range(96)))
        x = tensor(im)
        x += torch.randn_like(x) * r.random() * 0.07
        y = torch.tensor(truth, dtype=torch.float32)
        opt.zero_grad(set_to_none=True)
        z = m(x).flatten()
        loss = loss_fn(z, y)
        loss.backward()
        opt.step()
        sched.step()
        counts.append(float(((z >= 0) == y).float().mean()))
        if step % 200 == 0:
            print(step, round(float(np.mean(counts)), 4), flush=True)
            counts.clear()
        if step in [400, 800, steps]:
            save(m.state_dict(), OUT / f"w{step}.tsv")


@torch.inference_mode()
def predict(m, images):
    return np.concatenate(
        [m(tensor(images[i : i + 96])).flatten().numpy() for i in range(0, len(images), 96)]
    )


def images_for_page(page, rows, scale):
    a = pagearr(page, scale)
    for r in rows:
        x, y, b = [float(r[k]) for k in ("x", "y", "size")]
        require(
            0 <= x <= page.rect.width
            and 0 <= y <= page.rect.height
            and 0.01 <= b <= max(page.rect.width, page.rect.height),
            "Invalid location",
        )
        yield window(a, x * scale, y * scale, b * scale)


def test_inputs(split):
    sheet = labels(devset if split == "dev" else held)
    terms = set(WORDS)
    rows = read(TILES / ("full.tsv" if split == "dev" else "held.tsv"))
    bypage = defaultdict(list)
    for r in rows:
        if r["ref"] == "al116" and int(r["page"]) in sheet and r["word"] in terms:
            bypage[int(r["page"])].append(r)
    require(set(bypage) == set(sheet), "All selected pages are needed")
    gold = {(d, l, s): w for records in sheet.values() for d, l, s, w, *_ in records if w in terms}
    inputs = []
    examples = []
    with fitz.open(primary()) as book:
        for p, rr in sorted(bypage.items()):
            ids = {r[0] for r in sheet[p]}
            require(len(ids) == 1, p)
            order = sorted(rr, key=lambda r: (r["word"], int(r["n"])))
            inputs.extend(images_for_page(book[p - 1], order, 1))
            for r in order:
                x, y = float(r["x"]), float(r["y"])
                matched = [
                    (d, l, s)
                    for d, l, s, w, a, b, c, e in sheet[p]
                    if w == r["word"]
                    and abs(x - (a + c) / 2) <= 0.3 * (c - a)
                    and abs(y - (b + e) / 2) <= 0.3 * (e - b)
                ]
                require(len(matched) <= 1, r)
                examples.append(dict(doc=next(iter(ids)), match=matched[0] if matched else None, **r))
    return gold, examples, inputs


def sort_key(r):
    return (-float(r["combined"]), int(r["page"]), r["word"], int(r["n"]))


def weighted(rows, values, weight):
    for r, z in zip(rows, values, strict=True):
        # No reward beyond the visual score, only a penalty for a possible partial match.
        v = round(float(z), 4)
        yield dict(r, logit=v, combined=round(float(r["score"]) - weight * math.log1p(math.exp(-v)), 5))


def measure(rows, gold):
    ranked = sorted(rows, key=sort_key)
    seen = set()
    ranks = []
    for i, r in enumerate(ranked, 1):
        if r["match"] and r["match"] not in seen:
            seen.add(r["match"])
            ranks.append(i)
    n = len(gold)
    ap = sum(i / j for i, j in enumerate(ranks, 1)) / n if n else ""
    return dict(
        targets=n,
        windows=len(rows),
        found=len(seen),
        ap=round(ap, 6) if n else "",
        at28=sum(i <= 28 for i in ranks),
        at50=sum(i <= 50 for i in ranks),
        at87=sum(i <= 87 for i in ranks),
        all_at=ranks[-1] if n and len(seen) == n else "",
    )


def develop():
    g, r, im = test_inputs("dev")
    dev = []
    for steps in (400, 800, 1600):
        pred = predict(load(OUT / f"w{steps}.tsv"), im)
        for w in [0, 0.03, 0.07, 0.12, 0.2, 0.35, 0.6, 1, 2]:
            dev.append(dict(steps=steps, weight=w, **measure(list(weighted(r, pred, w)), g)))
    write(OUT / "dev.tsv", dev)
    print(dev[0])
    best = max(dev, key=lambda x: (x["ap"], -x["all_at"], -x["steps"], -x["weight"]))
    print("best", best)


ALPHA = 2


def compact(r):
    loc = ".".join(map(str, r["match"][1:])) if r["match"] else ""
    return dict(
        doc=r["doc"],
        pg=r["page"],
        word=r["word"],
        n=r["n"],
        x=r["x"],
        y=r["y"],
        size=r["size"],
        raw=r["score"],
        logit=r["logit"],
        new=r["combined"],
        target=loc,
    )


def evaluate(weights):
    g, r, im = test_inputs("test")
    require(len(r) == 1365 and len(g) == 28, "Test set changed")
    vals = predict(load(weights), im)
    tables = []
    for v in [0, ALPHA]:
        z = list(weighted(r, vals, v))
        for scope in ("all", *held, *WORDS):
            grp = [q for q in z if scope in ("all", q["doc"], q["word"])]
            target = {a: b for a, b in g.items() if scope in ("all", a[0], b)}
            tables.append(
                dict(variant="adjusted" if v else "visual", group=scope, **measure(grp, target))
            )
        print(tables[-9])
    OUT.mkdir(exist_ok=True, parents=True)
    write(OUT / "test.tsv", [compact(t) for t in z])
    write(OUT / "scores.tsv", tables)
    for name in ["test.tsv", "scores.tsv"]:
        if (BASE / name).exists():
            require(
                read(OUT / name) == read(BASE / name),
                f"New {name} differs, compare values in local/block.",
            )


def rank_user(pdf, ranks, name, model, top):
    from tiles_scan import chart

    require(
        name and len(name) < 48 and all(c.isalnum() or c in "-_" for c in name),
        "Simple run name required",
    )
    folder = OUT / "user" / name
    require(not folder.exists(), "Choose a new run name")
    rows = defaultdict(list)
    for r in read(ranks):
        if "-" in r["word"]:
            continue
        require(
            r["ref"] == "input"
            and r["word"] in SIGNLIST
            and 1 <= int(r["n"]) <= 7
            and math.isfinite(float(r["score"])),
            "Use the output from tiles_scan.py for your PDF",
        )
        rows[int(r["page"])].append(r)
    require(rows and 0 <= top <= 100, "Need one-sign queries and --top in 0..100")
    with fitz.open(pdf) as book:
        require(book.is_pdf and not book.needs_pass, "Supply a readable PDF")
        out = []
        for pg, z in sorted(rows.items()):
            require(1 <= pg <= len(book), "Invalid page")
            page = book[pg - 1]
            out.extend(rerank(page, z, model))
        out.sort(key=sort_key)
        folder.mkdir(parents=True)
        write(folder / "ranking.tsv", out)
        if top:
            chart(
                book,
                [
                    (
                        int(t["page"]),
                        t["word"],
                        int(t["n"]),
                        float(t["combined"]),
                        float(t["x"]),
                        float(t["y"]),
                        float(t["size"]),
                    )
                    for t in out
                ],
                folder,
                top,
            )
        print(len(out), "candidate frames in", folder.name)


def rerank(page, z, model):
    side = max(page.rect.width, page.rect.height)
    require(
        10 <= side <= 15500 and min(page.rect.width, page.rect.height) > 1,
        "Page too large or too small",
    )
    # Render small printed symbols at a usable scale, bounded by a page pixel limit.
    b = float(np.median([float(r["size"]) for r in z]))
    sc = min(4, 6000 / side, max(1, 22 / max(0.01, b)))
    im = list(images_for_page(page, z, sc))
    return list(weighted(z, predict(model, im), ALPHA))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["train", "dev", "test", "rank"])
    parser.add_argument("--pdf", type=Path)
    parser.add_argument("--ranks", type=Path)
    parser.add_argument("--run")
    parser.add_argument("--top", type=int, default=16)
    parser.add_argument("--weights", type=Path, default=BASE / "weights.tsv")
    args = parser.parse_args()
    if args.action == "train":
        train()
    if args.action == "dev":
        develop()
    if args.action == "test":
        evaluate(args.weights)
    if args.action == "rank":
        require(args.pdf and args.ranks and args.run, "Need --pdf, --ranks and --run")
        rank_user(args.pdf, args.ranks, args.run, load(args.weights), args.top)
