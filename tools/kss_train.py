"""Rebuild the optional visual finder locally from measured fonts, four PDFs and the extended layer."""

import math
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
import torch.nn.functional as TF
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kss_finder import CLASS as marks
from kss_finder import FINDER, K, net, pagearr

from khitan.core import CORPUS, LOCAL, SOURCES, index, read, require, sha, write
from khitan.database import load_layer
from khitan.sources import checked

F = SOURCES
CHARS = [chr(i) for i in range(0x18B00, 0x18CD6)]
locks = index(read(CORPUS / "sources.lock.tsv"), "id")
idx = {e["CWJ"]: ord(e["sign"]) - 0x18B00 for e in read(CORPUS / "codepoints.tsv")}


def meta():
    return read(F / "m_data_unicode_rona_tas2026_list.tsv")


def ink(im, n=64, margin=5, thr=60):
    a = np.asarray(im, dtype=np.uint8)
    pt = cv2.findNonZero((a >= thr).astype("uint8"))
    out = np.zeros((n, n), np.uint8)
    if pt is None:
        return out
    x, y, w, h = cv2.boundingRect(pt)
    inner = n - margin * 2
    a = a[y : y + h, x : x + w]
    # mild aspect normalization for condensed and irregular fonts
    m = max(w, h)
    he, wi = [min(inner, max(1, round(inner * (v / m) ** 0.68))) for v in (h, w)]
    i, j = (n - he) // 2, (n - wi) // 2
    out[i : i + he, j : j + wi] = cv2.resize(
        a, (wi, he), interpolation=cv2.INTER_AREA if m > inner else cv2.INTER_CUBIC
    )
    return out


def font_sheet(path):
    font = ImageFont.truetype(str(path), 104, layout_engine=ImageFont.Layout.BASIC)
    a = []
    for c in CHARS:
        img = Image.new("L", (198, 190), 0)
        ImageDraw.Draw(img).text((92, 92), c, font=font, fill=255, anchor="mm")
        a.append(ink(img))
    return np.stack(a)


def clip(a, rect, sc, border=0):
    x, y, x1, y1 = rect
    return a[
        max(0, int(y * sc) - border) : math.ceil(y1 * sc) + border,
        max(0, int(x * sc) - border) : math.ceil(x1 * sc) + border,
    ]


def reference_rt():
    doc = fitz.open(F / "RTref2.pdf")
    pv = {
        chr(int(k["menksoft"], 16)): chr(int(k["codepoint"], 16))
        if k["codepoint"]
        else "?" + k["cwj_no"] + "?"
        for k in meta()
        if k["menksoft"]
    }
    observed = {}
    for k in range(299, 307):
        p = doc[k - 1]
        sc = 7
        a = pagearr(p, sc)
        for b in p.get_text("rawdict")["blocks"]:
            for l in b.get("lines", []):
                for s in l["spans"]:
                    for o in s["chars"]:
                        if o["c"] not in pv:
                            continue
                        u = pv[o["c"]]
                        if u not in observed:
                            observed[u] = ink(clip(a, o["bbox"], sc))
    return observed


def label(w):
    # Frozen heuristic: exact class or literal 15-character prefix. Keep even
    # the historical treatment of decimal numbers when reproducing this run.
    for i, s in enumerate(marks[1:], 1):
        if w in s.split():
            return i
        if len(w) >= 15 and w[:15] in s.split():
            return i
    return 0


H = 37  # effective stride 4, no padding


def fp(X):
    return torch.as_tensor(np.stack(X)).float().unsqueeze(1) / 128.0 - 0.35


def mkfonts(*, with_backgrounds=True):
    for row in read(FINDER / "training.tsv"):
        require(sha(F / row["name"]) == row["sha256"], row["name"])
    for ref in ("al116", "al450", "al456", "RTref2") if with_backgrounds else ("al116", "RTref2"):
        checked(locks[ref], F)
    a = reference_rt()
    return [
        font_sheet(F / "KSL.ttf"),
        font_sheet(F / "BSKL.ttf"),
        np.stack([a.get(c, np.zeros((64, 64), np.uint8)) for c in CHARS]),
        font_sheet(F / "NotoSerifKhitanSmallScript-Regular.ttf"),
    ]


def art(token, font, rng):
    # 2x2 tiles, loosely match KSS type and handwritten ligatures
    F = font
    t = token.split("-")[:4]
    H0 = len(t)
    d = np.zeros((192, 192), np.uint8)
    for j, k in enumerate(t):
        # The original synthesis skipped the numeric alias 215 in font samples.
        # Keep it that way when reproducing this model, including its weaknesses.
        if k not in idx:
            continue
        ar = F[idx[k]]
        if ar.sum() < 100:
            ar = fonts[-1][idx[k]]
        cx = 64 if (j % 2 == 0 and H0 == j + 1) else 32 + 64 * (j % 2)
        cy = 64 if H0 <= 2 else 32 + 64 * (j // 2)
        sc = 100 if H0 == 1 else 65
        w, h = (int(rng.uniform(0.94, 1.2) * sc) for _ in (1, 2))
        if H0 == 2:
            h = int(h * 1.10)
        x = cx + 32 - w // 2 + rng.randint(-4, 4)
        y = cy + 32 - h // 2 + rng.randint(-4, 4)
        np.maximum(d[y : y + h, x : x + w], cv2.resize(ar, (w, h)), out=d[y : y + h, x : x + w])
    return d


def design(variant):
    rng = random.Random(1638)
    S = load_layer("extended")
    for v in S:
        # Original training used the 1985 number only in the five restored windows.
        # Keep this convention local. In particular it affects random draw order.
        if variant == "all215" or v["status"] == "补录":
            v["num"] = v["num"].replace("x460", "215")
    alls = [v["num"] for v in S if v["ok"] == "1" and label(v["num"]) == 0]
    fg = defaultdict(list)
    for c in range(1, K):
        for w in marks[c].split():
            for _ in range(18):
                fg[c].append(art(w, rng.choice(fonts), rng))
    for _ in range(5800):
        w = rng.choice(alls)
        if rng.random() < 0.32:
            w = rng.choice(rng.choice(marks[1:]).split())
            z = w.split("-")
            if len(z) < 3:
                w = rng.choice(alls)
            else:
                z[rng.randrange(len(z))] = rng.choice(alls).split("-")[0]
                w = "-".join(z)
        if not label(w):
            fg[0].append(art(w, rng.choice(fonts), rng))
    # hard negatives and in-domain variation on controlled sources
    ref = fitz.open(F / "al116.pdf")
    bypg = defaultdict(list)
    for r in S:
        if not r["box"] or r["ok"] != "1":
            continue
        c = label(r["num"])
        if not c and rng.random() > 0.26:
            continue
        p, x, y, xx, yy = map(int, r["box"].split(","))
        bypg[p].append((c, x, y, xx, yy))
    for p, ts in bypg.items():
        v = pagearr(ref[p - 1], 1)
        for c, x, y, xx, yy in ts:
            u = v[y:yy, x:xx]
            if u.size < 50:
                continue
            ph, pw = u.shape
            scale = 130 / max(ph, pw)
            w = max(1, round(pw * scale))
            h = max(1, round(ph * scale))
            if ph * 0.7 > pw:
                h = min(h, 117)
            x = 96 - w // 2
            y = 96 - h // 2
            d = np.zeros((192, 192), np.uint8)
            d[y : y + h, x : x + w] = cv2.resize(u, (w, h))
            fg[c].append(d)
    for k in fg:
        fg[k] = np.stack([cv2.resize(u, (66, 66), interpolation=cv2.INTER_AREA) for u in fg[k]])
    return fg


def resample(fg):
    rng = random
    choice = rng.random()
    t = rng.randint(1, K - 1) if choice < 0.65 else 0
    if 0.62 < choice < 0.85:
        # random page patch in sheet
        a = rng.choice(bgs)
        y = rng.randrange(a.shape[0] - H)
        x = rng.randrange(a.shape[1] - H)
        return a[y : y + H, x : x + H], 0
    z = fg[t]
    im = z[rng.randrange(len(z))]
    phi = rng.uniform(-7, 7)
    sc = rng.uniform(0.488, 0.727)
    m = cv2.getRotationMatrix2D((32.5, 32.5), phi, sc)
    m[0, 0] *= rng.uniform(0.85, 1.15)
    m[0, 1] += rng.uniform(-0.056, 0.056)
    m[1, 1] *= rng.uniform(0.93, 1.10)
    m[:, 2] = (18 + rng.uniform(-2.25, 2.25), 18 + rng.uniform(-2.25, 2.25)) - m[:, :2] @ np.array(
        [32.5, 32.5]
    )
    im = cv2.warpAffine(im, m, (H, H))
    if rng.random() < 0.70:
        a = rng.choice(bgs)
        y = rng.randrange(a.shape[0] - H)
        x = rng.randrange(a.shape[1] - H)
        b = a[y : y + H, x : x + H].copy()
        l = rng.randint(3, 7)
        b[l:-l, l:-l] = 0
        im = np.maximum(im, b)
    if rng.random() < 0.28:
        im = cv2.addWeighted(im, 0.5, cv2.dilate(im, kern), 0.5, 0)
    if rng.random() < 0.63:
        im = cv2.GaussianBlur(im, (5, 5), rng.uniform(0.24, 0.94))
    if rng.random() < 0.52:
        im = cv2.convertScaleAbs(im, alpha=rng.uniform(0.47, 1.55), beta=rng.uniform(-23, 13))
    return im, t


kern = cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))


def train(step, variant):
    global bgs, fonts
    random.seed(71)
    np.random.seed(71)
    torch.manual_seed(71)
    fonts = mkfonts()
    bgs = []
    for doc, p in [
        ("al116", 615),
        ("al450", 251),
        ("al450", 222),
        ("al456", 118),
        ("al116", 620),
        ("al116", 507),
        ("al450", 195),
        ("al456", 202),
        ("al116", 531),
        ("al116", 623),
        ("al450", 199),
        ("al450", 268),
    ]:
        with fitz.open(F / (doc + ".pdf")) as d:
            a = pagearr(d[p - 1], 1)
            for w in [0.64, 1, 1.38]:
                r = w * 920 / a.shape[1]
                bgs.append(cv2.resize(a, None, fx=r, fy=r))
    fg = design(variant)

    model = net().to(memory_format=torch.channels_last)
    print(K, model(torch.zeros(2, 1, H, H)).shape, [len(fg[i]) for i in range(K)], flush=True)
    op = torch.optim.AdamW(model.parameters(), lr=0.003)
    sched = torch.optim.lr_scheduler.OneCycleLR(op, 0.005, total_steps=step, pct_start=0.08)
    t0 = time.time()
    N = 0
    nb = 0
    ct = 0
    total = 0
    for i in range(1, step + 1):
        x, y = zip(*(resample(fg) for _ in range(96)))
        x = fp(x)
        y = torch.as_tensor(y)
        if i % 4 != 0:
            x += torch.randn_like(x) * random.random() * 0.155
        op.zero_grad(set_to_none=True)
        logits = model(x)[:, :, 0, 0]
        loss = TF.cross_entropy(logits, y)
        loss.backward()
        op.step()
        sched.step()
        cnt = logits.argmax(1) == y
        N += int(cnt[y > 0].sum())
        ct += int((y > 0).sum())
        nb += int(cnt[y == 0].sum())
        total += len(y)
        if i % 100 == 0 or i == step:
            print(
                i,
                round(float(loss.detach()), 4),
                round(N / ct, 3),
                round(nb / (total - ct), 3),
                round(time.time() - t0, 1),
                flush=True,
            )
            N = nb = ct = total = 0

    save(model.state_dict(), LOCAL / "finder" / (variant + ".tsv"))


def save(weights, file):
    rows = []
    for k, t in weights.items():
        flat = t.detach().numpy().reshape(-1)
        for i in range(0, len(flat), 96):
            rows.append(dict(key=k, offset=i, values=" ".join(str(x) for x in flat[i : i + 96])))
    write(file, rows)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--variant", choices=["original", "all215"], default="original")
    parser.add_argument("--steps", type=int, default=2400)
    args = parser.parse_args()
    require(args.steps >= 100, "need at least 100 steps")
    train(args.steps, args.variant)
