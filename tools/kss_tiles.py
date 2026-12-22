"""Read individual Khitan small-script signs. No text context or external services."""

import random
import sys
import time
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
import pymupdf as fitz
import torch
import torch.nn as nn
import torch.nn.functional as F

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kss_finder import pagearr
from kss_train import idx, ink, mkfonts, save

from khitan.core import DATA, LOCAL, SOURCES, read, require, sha, write
from khitan.database import load_layer
from khitan.sources import checked, selected

OUT = LOCAL / "tiles"
BASE = DATA / "studies/tiles"
K = len(idx)
IDS = {v: k for k, v in idx.items()}
trainset = ("Dao", "Xing", "Zhong")
devset = ("Ren",)
held = ("Gu", "Ling", "Xu")
cv2.setNumThreads(1)
torch.set_num_threads(3)


def network():
    def c(i, j, s=1):
        return nn.Sequential(nn.Conv2d(i, j, 3, s, bias=False), nn.BatchNorm2d(j), nn.SiLU())

    return nn.Sequential(
        c(1, 16), c(16, 24, 2), c(24, 36), c(36, 56, 2), c(56, 80), c(80, 120), nn.Conv2d(120, K + 1, 1)
    )


def groups(names):
    pages = defaultdict(list)
    for r in load_layer("extended"):
        if not r["box"] or r["ok"] != "1" or r["doc"] not in names:
            continue
        pg, x, y, xx, yy = map(int, r["box"].split(","))
        pages[pg].append((r, x, y, xx, yy))
    with fitz.open(SOURCES / "al116.pdf") as d:
        for pg, zs in sorted(pages.items()):
            a = pagearr(d[pg - 1], 1)
            for r, x, y, xx, yy in zs:
                yield r, a[y:yy, x:xx]


def boundaries(a, m):
    n = len(a)
    if m == 1:
        return [0, n]
    z = np.clip(a.astype(float) / 125, 0, 1).sum(1)
    cost = np.convolve(z, [0.12, 0.31, 0.38, 0.16, 0.03], mode="same")
    out = [0]
    for i in range(1, m):
        q = n * i / m
        rad = n * 0.245 / m
        js = np.arange(max(1, round(q - rad)), min(n, round(q + rad) + 1))
        out.append(
            int(js[(cost[js] + (0.48 * max(4, z.mean())) * ((js - q) / (rad + 0.1)) ** 2).argmin()])
        )
    return out + [n]


def parts(a, n):
    rows = (n + 1) // 2
    by = boundaries(a, rows)
    for y0, y1 in zip(by, by[1:]):
        b = a[y0:y1, :]
        m = 1 if y1 == len(a) and n % 2 else 2
        bx = boundaries(b.T, m)
        for x0, x1 in zip(bx, bx[1:]):
            yield b[:, x0:x1]


def refs():
    fonts = np.stack(mkfonts(with_backgrounds=False)).transpose(1, 0, 2, 3)
    return [[u for u in g if u.sum() > 2000] for g in fonts]


def train_pieces():
    sample = []
    for r, a in groups(trainset):
        c = r["num"].split("-")
        for u, p in zip(c, parts(a, len(c))):
            t = ink(p, thr=92)
            if np.count_nonzero(t > 120) > 80:
                sample.append((idx[u], t))
    return sample


def paste(d, a, x, y):
    h, w = a.shape
    H, W = d.shape
    i = max(y, 0)
    j = max(x, 0)
    k = min(y + h, H)
    l = min(x + w, W)
    if k > i and l > j:
        np.maximum(d[i:k, j:l], a[i - y : k - y, j - x : l - x], out=d[i:k, j:l])


def augment(banks, src, r):
    rand = r.random
    u = r.uniform
    ty = rand()
    if ty < 0.54:
        k = r.choice(src)
        im = r.choice(banks[k])
    else:
        k, im = r.choice(banks[-1])
    m = np.zeros((54, 54), np.uint8)
    size = u(28, 40)
    w, h = int(size * u(0.82, 1.07)), int(size * u(0.87, 1.11))
    dx, dy = r.randint(-3, 3), r.randint(-3, 3)
    t = rand()
    if t < 0.118:
        k = K
        if t < 0.105:
            dr = r.choice((-1, 1))
            if rand() < 0.5:
                dx += r.randint(14, 25) * dr
            else:
                dy += r.randint(14, 25) * dr
        else:
            w = h = r.randint(54, 88)
    x0 = (54 - w) // 2 + dx
    y0 = (54 - h) // 2 + dy
    paste(m, cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA), x0, y0)
    if rand() < 0.66:
        for _ in range(r.randint(1, 3)):
            sx, sy = r.choice([(-1, 0), (1, 0), (0, -1), (0, 1)])
            z = r.choice(banks[r.choice(src)])
            paste(
                m,
                cv2.resize(z, (w, h), interpolation=cv2.INTER_AREA),
                x0 + sx * (w + r.randint(-7, 4)),
                y0 + sy * (h + r.randint(-7, 4)),
            )
    rot = cv2.getRotationMatrix2D((26.5, 26.5), u(-7.0, 7.0), 0.645)
    rot[0, 1] += u(-0.053, 0.053)
    rot[0, 2] -= 12.5
    rot[1, 2] -= 12.5
    a = cv2.warpAffine(m, rot, (29, 29))
    if rand() < 0.6:
        a = cv2.GaussianBlur(a, (3, 3), u(0.2, 0.84))
    if rand() < 0.33:
        a = cv2.addWeighted(a, 0.6, cv2.dilate(a, None), 0.4, 0)
    if rand() < 0.55:
        a = cv2.convertScaleAbs(a, alpha=u(0.6, 1.55), beta=u(-24, 12))
    return a, k


def train(steps=5500, seed=3271):
    OUT.mkdir(exist_ok=True)
    torch.manual_seed(seed)
    r = random.Random(seed)
    fonts = refs()
    src = [i for i, x in enumerate(fonts) if x]
    samples = train_pieces()
    print("chars", len(src), len(samples), len(set(t[0] for t in samples)), flush=True)
    bank = fonts + [samples]
    model = network().to(memory_format=torch.channels_last)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.003)
    sched = torch.optim.lr_scheduler.OneCycleLR(optimizer, 0.005, total_steps=steps, pct_start=0.075)
    start = time.time()
    hit = []
    for step in range(1, steps + 1):
        imgs, g = zip(*(augment(bank, src, r) for _ in range(92)))
        x = torch.tensor(np.stack(imgs), dtype=torch.float32)[:, None] / 128 - 0.32
        x += torch.randn_like(x) * r.random() * 0.14
        y = torch.tensor(g)
        optimizer.zero_grad(set_to_none=True)
        logits = model(x)[:, :, 0, 0]
        loss = F.cross_entropy(logits, y)
        loss.backward()
        optimizer.step()
        sched.step()
        hit.append(float((logits.argmax(1) == y).float().mean()))
        if step % 200 == 0 or step == steps:
            print(
                step,
                round(np.mean(hit), 4),
                round(loss.detach().item(), 4),
                round(time.time() - start, 1),
                flush=True,
            )
            hit = []
        if step in [1600, 3600, steps]:
            save(model.state_dict(), OUT / f"w{step}.tsv")


def reader(weights=None):
    """Do not unpickle user data. Reassemble arrays from checked local numeric records."""
    model = network()
    state = model.state_dict()
    values = {key: [] for key in state}
    files = [weights] if weights is not None else [BASE / "weights1.tsv", BASE / "weights2.tsv"]
    for f in files:
        for r in read(f):
            k = r["key"]
            require(k in state and int(r["offset"]) == len(values[k]), "Invalid parameter or offset")
            dtype = int if state[k].dtype == torch.long else float
            values[k].extend(map(dtype, r["values"].split()))
    for k, t in state.items():
        require(t.numel() == len(values[k]), "Wrong tensor length " + k)
        v = torch.tensor(values[k], dtype=t.dtype).view(t.shape)
        require(torch.isfinite(v).all().item(), "Non-finite weight")
        state[k] = v
    model.load_state_dict(state)
    return model.eval().to(memory_format=torch.channels_last)


def encode(part):
    t = ink(part, thr=91)
    return np.stack(
        [
            cv2.copyMakeBorder(
                cv2.resize(t, (s, s), interpolation=cv2.INTER_AREA),
                (29 - s) // 2,
                (29 - s) // 2,
                (29 - s) // 2,
                (29 - s) // 2,
                cv2.BORDER_CONSTANT,
            )
            for s in (19, 23, 27)
        ]
    )


def features(a):
    h, w = a.shape
    t = ink(a, n=48, margin=4, thr=91)
    th = a > 96
    i = np.where(th.any(axis=0))[0]
    W = (i[-1] - i[0] + 1) if len(i) else 0
    att = np.array([h, W, h / W if W else 1, th.sum() / 128.0, (th.mean(axis=1) < 0.04).sum()])
    v = cv2.resize(a, (14, 14), interpolation=cv2.INTER_AREA)
    return np.r_[
        v.ravel() / 255, cv2.resize(t, (10, 10), interpolation=cv2.INTER_AREA).ravel() / 255, att
    ]


def fit_size():
    data = list(groups(trainset))
    x = np.stack([features(t[1]) for t in data])
    y = np.array([len(t[0]["num"].split("-")) for t in data])
    mu = x.mean(0)
    sig = np.maximum(x.std(0), 0.04)

    def f(x):
        a = (x - mu) / sig
        z = a[:, -5:]
        return np.c_[
            a,
            6 * z,
            np.abs(50 * z),
            (z * z) * 10,
            np.maximum(
                1 - np.abs(z[:, :, None] - np.linspace(-2, 4, 18)[None, None, :]) * 1.7, 0
            ).reshape(len(z), -1)
            * 5,
            np.ones(len(x)),
        ]

    a = f(x)
    b = np.linalg.solve(a.T @ a + 45 * np.eye(a.shape[1]), a.T @ np.eye(7)[y - 1])
    return lambda ts: f(np.stack([features(t) for t in ts])) @ b


@torch.inference_mode()
def eprob(model, ims):
    scores = []
    for i in range(0, len(ims), 120):
        v = torch.from_numpy(np.stack(ims[i : i + 120])).reshape(-1, 1, 29, 29).float() / 128 - 0.32
        s = model(v).reshape(-1, 3, K + 1)
        scores.extend(s.numpy())
    return np.stack(scores)


def best_three(s):
    return np.argsort(-s, kind="stable")[:3] + 1


def rawdev(names, weights=None):
    checked(next(r for r in selected("gather") if r["id"] == "al116"), SOURCES)
    clf = fit_size()
    samples = list(groups(names))
    m = reader(weights)
    ht = clf([a for r, a in samples])
    ix = []
    tokens = []
    for i, ((r, a), s) in enumerate(zip(samples, ht)):
        want = len(r["num"].split("-"))
        cuts = {}
        for n in sorted(set(list(best_three(s)) + [want])):
            l = len(tokens)
            tokens.extend(encode(x) for x in parts(a, n))
            cuts[n] = slice(l, l + n)
        ix.append(cuts)
    return [r for r, a in samples], ht, ix, eprob(m, tokens)


def pool(y, i=0):
    if i == 0:
        return y.mean(1)
    if i == 4:
        return torch.from_numpy(y).log_softmax(-1).exp().mean(1).log().numpy()
    return y[:, i - 1]


def rerank(ht, ix, logit, w):
    lp = torch.from_numpy(logit).log_softmax(1)[:, :K].amax(1).numpy()
    score = ht * 0.0 - 1e6
    for j, (h, ids) in enumerate(zip(ht, ix)):
        for n, sl in ids.items():
            if n not in best_three(h):
                continue
            score[j, n - 1] = h[n - 1] + w * lp[sl].mean()
    return score.argmax(1) + 1


def evaluate(raw):
    rs, ht, ix, prob = raw
    trn = [r for r, a in groups(trainset)]
    words = set(r["num"] for r in trn)
    signs = set(c for w in words for c in w.split("-"))
    y = pool(prob)
    length = rerank(ht, ix, y, 2.0)
    data = []
    private = []
    for i, r in enumerate(rs):
        u = r["num"]
        cs = u.split("-")
        n = len(cs)
        l = length[i]
        z = y[ix[i][n], :K]
        ranks = 1 + ((-z).argsort(axis=1, kind="stable")).argsort(axis=1, kind="stable")
        truth = [int(rank[idx[c]]) for rank, c in zip(ranks, cs)]
        guess = "-".join(IDS[j] for j in z.argmax(1))
        auto = "-".join(IDS[j] for j in y[ix[i][l], :K].argmax(1))
        private.append(
            dict(
                doc=r["doc"],
                edition=r["edition"],
                slot=r["slot"],
                reference=u,
                fixed=guess,
                auto=auto,
                box=r["box"],
            )
        )
        data.append(
            dict(
                doc=r["doc"],
                line=int(r["edition"]),
                slot=int(r["slot"]),
                length=n,
                guess=int(l),
                word_seen=int(u in words),
                seen="".join("1" if c in signs else "0" for c in cs),
                ranks=",".join(map(str, truth)),
                auto_ok=int(auto == u),
            )
        )
    return data, private


def summary(data):
    rows = []
    for doc in (*held, "all"):
        subset = [x for x in data if x["doc"] == doc or doc == "all"]
        if not subset:
            continue
        for scene in ("all", "seen", "new", "unseen_sign"):
            q = [
                x
                for x in subset
                if scene == "all"
                or scene == "seen"
                and x["word_seen"]
                or scene == "new"
                and not x["word_seen"]
                or scene == "unseen_sign"
                and "0" in x["seen"]
            ]
            if not q:
                continue
            ranks = [[int(z) for z in x["ranks"].split(",")] for x in q]
            v = [
                j
                for a, x in zip(ranks, q)
                for j, l in zip(a, x["seen"])
                if scene != "unseen_sign" or l == "0"
            ]
            rows.append(
                dict(
                    doc=doc,
                    slice=scene,
                    words=len(q),
                    length_ok=sum(x["length"] == x["guess"] for x in q),
                    known_ok=sum(max(t) == 1 for t in ranks),
                    auto_ok=sum(x["auto_ok"] for x in q),
                    signs=len(v),
                    top=sum(t == 1 for t in v),
                    top5=sum(t <= 5 for t in v),
                )
            )
    return rows


def run():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("task", choices=("train", "hold", "dev", "check"))
    cli.add_argument(
        "--weights",
        type=Path,
        help="Local numeric TSV, e.g. local/tiles/w5500.tsv. Defaults to the two public parts.",
    )
    args = cli.parse_args()
    if args.task == "train":
        require(args.weights is None, "training always starts from scratch")
        train()
        return
    if args.task == "check":
        reader(args.weights)
        print("Read all model parameters for", len(idx), "signs.")
        return
    is_test = args.task == "hold"
    raw = rawdev(held if is_test else devset, args.weights)
    rows, private = evaluate(raw)
    name = OUT / args.task
    write(name.with_suffix(".tsv"), rows)
    write(OUT / (args.task + "_words.tsv"), private)
    sums = summary(rows)
    write(OUT / (args.task + "_scores.tsv"), sums)
    for s in sums:
        if s["slice"] == "all":
            print(s)
    if is_test:
        for filename in ("hold.tsv", "hold_scores.tsv"):
            require(
                sha(OUT / filename) == sha(BASE / filename), "Different from public result: " + filename
            )
        print("Identical scores and ranks for", len(rows), "blocks.")


if __name__ == "__main__":
    run()
