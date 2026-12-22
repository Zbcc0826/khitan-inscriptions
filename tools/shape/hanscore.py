"""Evaluate the two independent sets of historical Han handwriting."""

import csv
import math

import cv2 as c
import numpy as np
from hanc import DB, D, R, V, page
from hanlex import rawtoyo
from hantrain import canon, embed, load, norm
from PIL import ImageFont


def boxes0(n):
    return np.load(D / f"{n}_boxes.npy")


def textpos():
    a = {}
    source = {n: "".join(rows) for n, rows in rawtoyo().items()}
    with (DB / "labels.tsv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            n, j = row["page"], int(row["column"])
            for k, value in enumerate(row["indices"].split(), 1):
                ch = source[n][int(value) - 1] if value.isdecimal() else value
                if ch not in ".-?":
                    a[n, j, k] = ch
    assert len(a) == 1836 and sum(n == "D" for n, j, k in a) == 1060
    return a


def frame(n, b):
    a = page(n)
    x, y, u, v = b
    return a[y:v, x:u]


def tile(a, method=0, n=40):
    z = c.GaussianBlur(a, (5, 5), 0.8)
    if not method:
        b = np.clip((z.astype("float32") - 104) * 3.0, 0, 255).astype("uint8")
        return c.resize(b, (n, n), interpolation=c.INTER_AREA)
    b = np.clip((z.astype("float32") - 112) * 4.2, 0, 255).astype("uint8")
    if method == 1:
        t = np.zeros_like(b)
        pts = c.connectedComponentsWithStats((b > 75).astype("uint8"), 8)
        ns, cl, st, ctr = pts
        tot = np.prod(b.shape)
        for j in range(1, ns):
            x, y, w, h, area = st[j]
            if area / tot < 0.0009:
                continue
            if not 0.05 < (x + w / 2) / b.shape[1] < 0.95 or not 0.05 < (y + h / 2) / b.shape[0] < 0.95:
                continue
            if area / tot < 0.006 and (
                x == 0 or y == 0 or x + w >= b.shape[1] - 1 or y + h >= b.shape[0] - 1
            ):
                continue
            t[cl == j] = b[cl == j]
        b = t
    return canon(b, n, 3)


def hanencode(net, file=""):
    ts = textpos()
    bs = {n: boxes0(n) for n in "DX"}
    print(len(ts), flush=True)
    blocks = [frame(n, bs[n][j - 1, k - 1]) for n, j, k in ts]
    tiles = [np.stack([tile(a, method=m) for a in blocks]) for m in [0, 1]]
    v = np.stack([embed(net, a) for a in tiles])
    if file:
        np.savez_compressed(
            D / (file + ".npz"),
            loc=np.array([f"{n}{j}.{k}" for n, j, k in ts]),
            chs=np.array(list(ts.values())),
            imgs=np.stack(tiles),
            em=v,
        )
    return ts, v, tiles


def rows(show=False):
    syms, net = load()
    ts, v, tiles = hanencode(net, file="historical")
    x = norm(net.cls.detach()).numpy()
    xy = v @ x.T
    y = np.array([syms.find(c) for c in ts.values()])
    print("omitted", sum(y < 0), "".join(k for k in set(ts.values()) if k not in syms))
    out = []
    for scores in [*xy, xy.mean(0)]:
        r = (scores > scores[np.arange(len(ts)), y][:, None]).sum(1) + 1
        r[y < 0] = 99999
        out.append(r)
        for n in "DX":
            sub = np.array([k[0] == n for k in ts])
            print(n, sub.sum(), [round((r[sub] <= k).mean(), 3) for k in (1, 3, 10, 50)], flush=True)
    r = out[-1]
    s = xy.mean(0)
    pred = np.array(list(syms))[np.argmax(s, axis=1)]
    for n in "DX":
        for j in range(3, 37):
            mask = np.array([k[0] == n and k[1] == j for k in ts])
            if not mask.sum():
                continue
            if show or (r[mask] > 10).sum() > 3:
                print(
                    n,
                    j,
                    (r[mask] > 10).sum(),
                    "".join(
                        [
                            "." if r[i] == 1 else (ch if r[i] <= 4 else pred[i])
                            for i, ch in enumerate(ts.values())
                            if mask[i]
                        ]
                    ),
                )
    sus = [
        (i, f"{n}{j}.{k}", ch, pred[i], r[i])
        for i, ((n, j, k), ch) in enumerate(ts.items())
        if r[i] > 20
    ]
    with (D / "hanreview.tsv").open("w") as f:
        for row in sus:
            print(*row, sep="\t", file=f)
    print("Need check", len(sus))


def contacterror(lo=0, hi=100, name="herr", cc=10):
    from PIL import Image, ImageDraw

    ff = ImageFont.truetype(str(R / "WenKaiTC.ttf"), 15)
    t = [z.split() for z in (D / "hanreview.tsv").read_text().splitlines()][lo:hi]
    if not t:
        return
    ts = textpos()
    ks = list(ts)
    w, h = 87, 91
    a = Image.new("L", (cc * w, h * math.ceil(len(t) / cc)), 244)
    e = ImageDraw.Draw(a)
    for i, (ident, label, gold, got, rank) in enumerate(t):
        n, j, k = ks[int(ident)]
        x, y = (i % cc * w, i // cc * h)
        z = Image.fromarray(frame(n, boxes0(n)[j - 1, k - 1])).resize((67, 68))
        a.paste(z, (x + 4, y + 18))
        e.text((x, y + 1), label, fill=55, font=ImageFont.load_default(size=11))
        e.text((x + 43, y - 2), gold + got, fill=0, font=ff)
    a.save(V / (name + ".png"))


if __name__ == "__main__":
    rows()
    contacterror()
