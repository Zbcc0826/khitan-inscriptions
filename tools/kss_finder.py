"""Offline KSS page finder. Only numeric TSV parameters are read. No model deserialization."""

import sys
from argparse import ArgumentParser
from contextlib import ExitStack
from pathlib import Path

import cv2
import numpy as np
import pymupdf as fitz
import torch
import torch.nn as nn
import torch.nn.functional as F

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from khitan.core import CORPUS, DATA, LOCAL, SOURCES, index, read, require, write
from khitan.sources import checked

FINDER = DATA / "studies/finder"
CLASS = [r["codes"] for r in read(FINDER / "classes.tsv")]
K = len(CLASS)
WIDTHS = "312,419,555,720,936,1216"
REPORT_FIELDS = "source page label score x y size".split()
torch.set_num_threads(3)
cv2.setNumThreads(1)


def pagearr(p, sc=6):
    pix = p.get_pixmap(matrix=fitz.Matrix(sc, sc), colorspace=fitz.csGRAY)
    return 255 - np.frombuffer(pix.samples, dtype="uint8").reshape(pix.height, pix.width)


def net():
    def c(i, o, s=1):
        return nn.Sequential(nn.Conv2d(i, o, 3, s, bias=False), nn.BatchNorm2d(o), nn.SiLU())

    return nn.Sequential(
        c(1, 12, 1),
        c(12, 16, 2),
        c(16, 24),
        c(24, 32, 2),
        c(32, 40),
        c(40, 48),
        c(48, 64),
        nn.Conv2d(64, K, 1),
    )


def decode(a, model, rr):
    x = torch.from_numpy(a).float()[None, None] / 128.0 - 0.35
    z = model(x).squeeze(0)
    obj = z[1:] - z[0:1]
    # suppress high scores assigned to another known class
    obj -= 0.65 * (obj.max(dim=0, keepdim=True)[0] - obj)
    mask = F.max_pool2d(obj, 5, stride=1, padding=2) == obj
    top = obj.masked_fill(~mask, -1e8).flatten(1).topk(9, dim=1)
    values = top.values.numpy()
    ids = top.indices.numpy()
    w0 = obj.shape[2]
    return [
        (
            k + 1,
            round(float(s), 3),
            round((18 + (i % w0) * 4) / rr, 2),
            round((18 + (i // w0) * 4) / rr, 2),
            round(23 / rr, 2),
        )
        for k in range(len(values))
        for s, i in zip(values[k], ids[k])
    ]


def collapse(rows):
    res = []
    for r in sorted(rows, key=lambda a: -a[1]):
        k, _, x, y, w = r
        if sum(z[0] == k for z in res) >= 5:
            continue
        if not any(
            z[0] == k and (x - z[2]) ** 2 + (y - z[3]) ** 2 < (0.66 * max(w, z[4])) ** 2 for z in res
        ):
            res.append(r)
    return res


def single(doc, n, p, model, scales):
    b = doc[p - 1]
    W = b.rect.width
    require(W > 0 and 0.06 <= b.rect.height / W <= 5, "provide an upright page, not a strip")
    seq = []
    s = max(scales) / W
    zoom = min(5, s * 1.24)
    require(W * zoom >= 8, "page too small")
    a = pagearr(b, zoom)
    v = np.percentile(a[::4, ::4], (15, 99.7))
    u, light = v
    a = (
        cv2.convertScaleAbs(a, alpha=243 / max(39, light - u), beta=-u * 243 / max(39, light - u))
        if light - u < 213 or u > 12
        else a
    )
    for size in scales:
        r = size / a.shape[1]
        v = cv2.resize(a, None, fx=r, fy=r, interpolation=cv2.INTER_AREA)
        if min(v.shape) >= 49:
            seq.extend(decode(v, model, size / W))
    require(seq, f"no adequate page size: {n} p{p}")
    return [(n, p, *t) for t in collapse(seq)]


def load_model(weights=FINDER / "weights.tsv"):
    model = net()
    state = model.state_dict()
    vals = {k: [] for k in state}
    for row in read(weights):
        k = row["key"]
        require(k in state and int(row["offset"]) == len(vals[k]), "invalid finder parameter")
        dtype = int if state[k].dtype == torch.long else float
        vals[k].extend(map(dtype, row["values"].split()))
    for k, t in state.items():
        require(t.numel() == len(vals[k]), "wrong tensor length: " + k)
        value = torch.tensor(vals[k], dtype=t.dtype).view(t.shape)
        require(torch.isfinite(value).all().item(), "non-finite weight")
        state[k] = value
    model.load_state_dict(state)
    return model.eval().to(memory_format=torch.channels_last)


def widths(s):
    res = list(map(int, s.split(",")))
    require(
        1 <= len(res) <= 14 and min(res) >= 220 and max(res) <= 2048,
        "provide 1–14 widths between 220 and 2048",
    )
    return res


def locate(args, stack):
    if args.pdf is not None:
        pdf = stack.enter_context(fitz.open(args.pdf))
        last = args.last if args.last is not None else len(pdf)
        require(1 <= args.first <= last <= len(pdf), "wrong page range")
        return {"input": pdf}, [
            ("input", p, widths(args.widths or WIDTHS)) for p in range(args.first, last + 1)
        ]
    require(
        args.first == 1 and args.last is None and args.widths is None,
        "edition scan uses fixed pages and widths",
    )
    locks = index(read(CORPUS / "sources.lock.tsv"), "id")
    docs, plan = {}, []
    for row in read(FINDER / "pages.tsv"):
        name, p = row["id"], int(row["page"])
        if args.ref and name not in args.ref:
            continue
        if name not in docs:
            docs[name] = stack.enter_context(fitz.open(checked(locks[name], args.dir)))
        require(1 <= p <= len(docs[name]), row)
        plan.append((name, p, widths(row["widths"])))
    require(plan and set(args.ref) <= set(docs), "unknown source. Check pages.tsv")
    return docs, plan


def preview(docs, hits, path):
    from PIL import Image, ImageDraw, ImageFont

    cols = min(6, len(hits))
    if not cols:
        return
    font = ImageFont.load_default(size=13)
    w, h = 182, 297
    sheet = Image.new("L", (cols * w, h * ((len(hits) + cols - 1) // cols)), 240)
    d = ImageDraw.Draw(sheet)
    for i, (n, p, k, s, x, y, z) in enumerate(hits):
        a = docs[n][p - 1]
        rect = fitz.Rect(x - 0.92 * z, y - 1.52 * z, x + 0.92 * z, y + 1.52 * z) & a.rect
        lx = i % cols * w
        ly = i // cols * h
        zoom = min((w - 8) / rect.width, (h - 38) / rect.height, 10)
        px = a.get_pixmap(clip=rect, matrix=fitz.Matrix(zoom, zoom), colorspace=fitz.csGRAY)
        d.text((lx + 4, ly + 1), f"{i + 1}  {n} p{p}   #{k}", fill=6, font=font)
        d.text((lx + 4, ly + 17), f"({x:.1f},{y:.1f})   {s:.2f}", fill=28, font=font)
        sheet.paste(
            Image.frombytes("L", (px.width, px.height), px.samples), (lx + (w - px.width) // 2, ly + 34)
        )
    sheet.save(path)


def report(docs, raw, folder, labels, count):
    # Tie order is source ID, numeric page and stable in-page order.
    rows = []
    folder.mkdir(parents=True, exist_ok=False)
    for k in sorted(labels):
        found = sorted((t for t in raw if t[2] == k and t[3] > -1e7), key=lambda t: (-t[3], t[0], t[1]))
        rows.extend(dict(rank=i, **dict(zip(REPORT_FIELDS, r))) for i, r in enumerate(found, 1))
        if count:
            preview(docs, found[:count], folder / f"class-{k:02}.png")
    write(folder / "ranking.tsv", rows, ["rank"] + REPORT_FIELDS)
    print(f"{len(rows)} candidates. Review the original page before transcribing. Output: {folder}")


def main():
    cmd = ArgumentParser(description=__doc__)
    source = cmd.add_mutually_exclusive_group(required=True)
    source.add_argument("--pdf", type=Path, help="your own PDF, locally")
    source.add_argument("--ref", nargs="+", default=[], help="one or more sources from pages.tsv")
    source.add_argument("--all", action="store_true", help="all pages.tsv entries with locked versions")
    cmd.add_argument("--dir", type=Path, default=SOURCES)
    cmd.add_argument("--first", type=int, default=1)
    cmd.add_argument("--last", type=int)
    cmd.add_argument("--widths", help="target render widths for a local PDF, separated by commas")
    cmd.add_argument("--labels", default="1,2,3", help="e.g. 1,2 or all, see classes.tsv")
    cmd.add_argument(
        "--sheets",
        type=int,
        default=12,
        help="top candidates in each local contact sheet, zero skips PNGs",
    )
    cmd.add_argument("--weights", type=Path, default=FINDER / "weights.tsv")
    cmd.add_argument("--run", default="scan", help="new output name under local/finder/")
    args = cmd.parse_args()
    require(
        args.run.isascii() and args.run.replace("-", "").replace("_", "").isalnum(), "invalid run name"
    )
    folder = LOCAL / "finder" / args.run
    require(not folder.exists(), "choose a new --run name to keep previous results")
    labels = set(range(1, K)) if args.labels == "all" else set(map(int, args.labels.split(",")))
    require(
        labels and labels <= set(range(1, K)) and 0 <= args.sheets <= 60, "check labels and sheet size"
    )
    model = load_model(args.weights)
    with ExitStack() as stack, torch.no_grad():
        docs, plan = locate(args, stack)
        rows = []
        for i, (name, page, scales) in enumerate(plan, 1):
            rows.extend(single(docs[name], name, page, model, scales))
            if i % 10 == 0:
                print(f"{i}/{len(plan)}", flush=True)
        report(docs, rows, folder, labels, args.sheets)


if __name__ == "__main__":
    main()
