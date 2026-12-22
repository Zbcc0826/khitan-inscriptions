"""Search PDFs for sign groups, export reviewed locations and a local contact sheet."""

import csv
from argparse import ArgumentParser
from collections import defaultdict
from contextlib import ExitStack
from pathlib import Path

import cv2
import numpy as np
import pymupdf as fitz
import torch
import torch.nn.functional as F
from kss_finder import pagearr
from kss_tiles import OUT, idx, reader
from PIL import Image, ImageDraw, ImageFont

from khitan.core import DATA, atomic, read, require, sha, write
from khitan.database import load_layer
from khitan.sources import checked, selected


def arrpage(pg, nn):
    zoom = min(5, max(1.5, nn / pg.rect.width * 1.14))
    a = pagearr(pg, zoom)
    lo, hi = np.percentile(a[1::4, ::4], [15, 99.7])
    if hi - lo < 221 or lo > 9:
        a = np.uint8(np.clip((a.astype(np.float32) - lo) * (249 / max(40, hi - lo)), 0, 255))
    return a


def center_filter(a):
    b = np.float32(a)
    dark = cv2.boxFilter(b, -1, (15, 15))
    # allow a slight edge shift
    return ((dark > 13) & (dark < 192))[14:-14:4, 14:-14:4]


@torch.inference_mode()
def maps(a, model, ic):
    filt = center_filter(a)
    H, W = filt.shape
    out = np.full((H, W, len(ic)), -40, np.float32)
    w = model[-1].weight[:, :, 0, 0]
    b = model[-1].bias
    pick = torch.tensor(ic)
    for o in range(0, H, 95):
        u = a[4 * o : 4 * (o + 95 - 1) + 29]
        m = torch.from_numpy(u).float()[None, None] / 128 - 0.32
        z = model[:-1](m)[0].permute(1, 2, 0)
        use = filt[o : o + z.shape[0]]
        h = z[torch.from_numpy(use)]
        vals = []
        for x in h.split(16384):
            cls = F.linear(x, w, b)
            prior = cls.amax(1, keepdim=True)
            vals.append((cls.index_select(1, pick) - 0.80 * prior - 0.20 * cls[:, -1:]).numpy())
        out[o : o + z.shape[0]][use] = np.concatenate(vals)
    return np.ascontiguousarray(out.transpose(2, 0, 1))


def clean(heat):
    t = cv2.dilate(heat, None)
    return np.clip(np.maximum(heat, np.maximum(t - 0.45, cv2.dilate(t, None) - 2.5)), -14, 6)


def tpl(n):
    rows = (n + 1) // 2
    return [
        (0 if n == j + 1 and n % 2 else 4 * (j % 2) - 2, 5 * (j // 2) - round(2.5 * (rows - 1)))
        for j in range(n)
    ]


def one(smap, word, w, shape, limit=7):
    dxdy = tpl(len(word))
    h, wi = shape
    dx = max(x for x, y in dxdy)
    dy0 = -min(y for x, y in dxdy)
    dy1 = max(y for x, y in dxdy)
    if h < dy0 + dy1 + 6 or wi < dx * 2 + 6:
        return []
    R = []
    for (sx, sy), z in zip(dxdy, word):
        R.append(smap[z][dy0 + sy : h - dy1 + sy, dx + sx : wi - dx + sx])
    score = sum(R) / len(R)
    if len(R) > 1:
        score += 0.2 * np.minimum.reduce(R)
    # Retrieve centers of separate peaks
    mask = (score == cv2.dilate(score, np.ones((9, 9), np.uint8))) & (score > -8)
    j, i = np.nonzero(mask)
    vals = score[j, i]
    order = np.argsort(-vals, kind="stable")[: limit + 2]
    return [
        (float(vals[q]), (14 + 4 * (i[q] + dx)) / w, (14 + 4 * (j[q] + dy0)) / w, 18 / w) for q in order
    ]


def search(pg, model, words, widths, limit=7):
    require(1 <= limit <= 128, "Set limit in 1..128")
    targets = {v: v.split("-") for v in words}
    ic = sorted({t for w in targets.values() for t in w})
    ids = [idx[v] for v in ic]
    a = arrpage(pg, max(widths))
    raw = defaultdict(list)
    for target in widths:
        r = target / a.shape[1]
        u = cv2.resize(a, None, fx=r, fy=r, interpolation=cv2.INTER_AREA)
        if min(u.shape) < 58:
            continue
        m = maps(u, model, ids)
        signs = {k: clean(t) for k, t in zip(ic, m)}
        for word, parts0 in targets.items():
            raw[word] += one(signs, parts0, target / pg.rect.width, m.shape[1:], limit)
    out = {}
    for word, rs in raw.items():
        keep = []
        for s, x, y, b in sorted(rs, key=lambda x: -x[0]):
            if any((x - x0) ** 2 + (y - y0) ** 2 < (0.98 * max(b, b0)) ** 2 for _, x0, y0, b0 in keep):
                continue
            keep.append(tuple(round(float(z), 3) for z in (s, x, y, b)))
            if len(keep) >= limit:
                break
        out[word] = keep
    return out


qs0 = "162-362-118-262 104-362-246-262 339-235 162-264 025-189-098 052-334-341 052-334-020 321-261-051-122 321-261-051-098-222".split()

qs = (
    qs0
    + """104-362 162-362 118-262 246-262 068-334 068-334-341 308-261-051-122 320-261-051-122 137-341 162-341 308-189-123 119-251 331-251 280-140 139-098-051-122 280 262 119 026 026-244-334 189-122 052-334-361 247-165 025 261-019 036-264 020-131-345 244-357 028-264 021-251 340-127 321-261 321-151 320-144""".split()
)


def widths(k, pg):
    if k == "al116" and pg < 630:
        return [540, 700, 900, 1160]
    if k in (
        "al350",
        "al262",
        "al420",
        "al378",
        "al356",
        "al302",
        "al308",
        "al324",
        "al336",
        "al340",
        "al346",
        "al352",
        "al366",
        "al428",
        "al478",
        "al408",
        "al276",
        "al494",
        "al398",
        "al368",
    ):
        return [1000, 1290, 1660, 2130, 2700]
    if k in ("al2", "al4", "al676", "al456"):
        return [740, 1000, 1350, 1780]
    return [640, 851, 1128, 1500, 1990]


def order(k):
    if k in ["al350", "al262", "al354", "al420", "al378"]:
        return 0
    if k in ["al116"]:
        return 1
    if k in ["al450", "al428", "Yeluniangzi", "MN10332", "MN10333", "al302", "al346"]:
        return 2
    if k not in ["al456", "al2", "al4", "al676"]:
        return 3
    return 4


def selected_queries(raw):
    a = list(dict.fromkeys(raw))
    require(1 <= len(a) <= 64, "Enter 1–64 groups")
    for query in a:
        pieces = query.split("-")
        require(1 <= len(pieces) <= 7 and all(x in idx for x in pieces), "Invalid query " + query)
    return a


def wlist(width):
    a = sorted(set(map(int, width.split(","))))
    require(1 <= len(a) <= 20 and min(a) >= 135 and max(a) <= 3400, "Select 1–20 widths in 135..3400")
    return a


HEAD = "ref page word n score x y size".split()


def scan(doc, model, pages, terms):
    for pn, scales in pages:
        require(1 <= pn <= len(doc), "Unknown page")
        pg = doc[pn - 1]
        require(
            0.1 <= pg.rect.height / pg.rect.width <= 5,
            "Upright, ordinary pages required",
        )
        require(
            max(pg.rect.width, pg.rect.height) * min(5, max(1.5, max(scales) / pg.rect.width * 1.14))
            <= 15500,
            "Use a smaller page",
        )
        results = search(pg, model, terms, scales)
        for w, hs in results.items():
            for rank, row in enumerate(hs, 1):
                yield [pn, w, rank, *row]


def chart(doc, rows, where, top):
    # Draw only in local/. The image never leaves this computer.
    for w in dict.fromkeys(t[1] for t in rows):
        hits = sorted([t for t in rows if t[1] == w], key=lambda t: -t[3])[:top]
        if not hits:
            continue
        tile = 219
        cols = min(4, len(hits))
        step = 282
        canvas = Image.new("RGB", (tile * cols, step * ((len(hits) + cols - 1) // cols)), "#f4f5f4")
        pen = ImageDraw.Draw(canvas)
        font = ImageFont.load_default(size=13)
        for i, (page, word, n, s, x, y, b) in enumerate(hits):
            a = i % cols * tile
            o = i // cols * step
            pen.text((a + 5, o + 3), f"#{i + 1}    p{page}    {word}", font=font, fill="#263f43")
            p = doc[page - 1]
            rect = fitz.Rect(x - 2.9 * b, y - 4.9 * b, x + 2.9 * b, y + 4.9 * b) & p.rect
            sc = min(209 / rect.width, 225 / rect.height)
            pm = p.get_pixmap(matrix=fitz.Matrix(sc, sc), clip=rect, colorspace=fitz.csGRAY)
            im = Image.frombytes("L", (pm.width, pm.height), pm.samples)
            ix = a + (tile - im.width) // 2
            iy = o + 22 + (227 - im.height) // 2
            canvas.paste(im, (ix, iy))
            yc = iy + int(y * sc - pm.y)
            pen.line((ix - 4, yc, ix + 3, yc), fill="#b34331", width=2)
            pen.text((a + 7, o + 252), f"{x:.1f}, {y:.1f}   score {s:.2f}", fill="#313539", font=font)
        canvas.save(where / (w + ".png"))


def run_user(args):
    words = selected_queries(args.words)
    widths0 = wlist(args.widths)
    require(
        args.run and len(args.run) < 48 and all(c.isalnum() or c in "-_" for c in args.run),
        "Simple run name required",
    )
    require(0 <= args.top <= 100, "Select 0–100 previews")
    out = OUT / "user" / args.run
    require(not out.exists(), "Pick a new --run name to preserve previous results")
    with fitz.open(args.pdf) as doc:
        require(doc.is_pdf and not doc.needs_pass, "Supply a locally readable PDF")
        require(
            1 <= args.first <= (args.last if args.last is not None else len(doc)) <= len(doc),
            "Invalid page range",
        )
        pages = ((i, widths0) for i in range(args.first, (args.last or len(doc)) + 1))
        rows = list(scan(doc, reader(args.weights), pages, words))
        out.mkdir(parents=True)
        write(out / "ranking.tsv", [dict(zip(HEAD, ["input", *z])) for z in rows], HEAD)
        if args.top:
            chart(doc, rows, out, args.top)
    print(len(rows), "windows in", out.name)


def run_benchmark(args):
    lock = {e["id"]: e for e in selected("gather-scan")}
    if args.test == "held":
        from kss_tiles import held

        numbers = {
            int(r["box"].split(",")[0])
            for r in load_layer("extended")
            if r["doc"] in held and r["box"] and r["ok"] == "1"
        }
        require(len(numbers) == 39, "Expected 39 pages, check extended layer")
        pages = [{"ref": "al116", "page": n} for n in sorted(numbers)]
    elif args.test == "full":
        pages = read(DATA / "studies/gather/pages.tsv")
        pages.sort(key=lambda r: order(r["ref"]))
    else:
        pages = read(DATA / "studies/tiles/samples.tsv")
    terms = selected_queries(qs)
    m = reader(args.weights)
    out = OUT / (args.test + ".tsv")
    with ExitStack() as stack, atomic(out) as new, new.open("w", encoding="utf-8", newline="") as t:
        books = {}
        writer = csv.writer(t, delimiter="\t", lineterminator="\n")
        writer.writerow(HEAD)
        for i, row in enumerate(pages):
            k = row["ref"]
            pg = int(row["page"])
            if k not in books:
                books[k] = stack.enter_context(fitz.open(checked(lock[k])))
            for z in scan(books[k], m, [(pg, widths(k, pg))], terms):
                writer.writerow([k, *z])
            if i % 50 == 0:
                print(i + 1, "/", len(pages), k, pg, flush=True)
    print(out.name, sha(out))
    return out


def main():
    cli = ArgumentParser(description=__doc__)
    g = cli.add_mutually_exclusive_group(required=True)
    g.add_argument("--pdf", type=Path)
    g.add_argument("--test", choices=["samples", "held", "full"])
    cli.add_argument("--first", type=int, default=1)
    cli.add_argument("--last", type=int)
    cli.add_argument("--words", nargs="+", default=["025-189-098", "052-334-341"])
    cli.add_argument("--run", default="sample")
    cli.add_argument("--top", type=int, default=12)
    cli.add_argument("--widths", default="540,700,900,1160,1520,1990")
    cli.add_argument("--weights", type=Path)
    args = cli.parse_args()
    if args.test:
        run_benchmark(args)
    else:
        run_user(args)


if __name__ == "__main__":
    main()
