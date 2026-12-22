"""Reconstruct local image inputs from hash-checked PDF sources. No network access."""

import csv
import hashlib
import io
import re
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if not __debug__:
    raise RuntimeError("Run without -O")
H = ROOT / "local" / "zhun"
U = H / "rerun"
U.mkdir(exist_ok=True, parents=True)
V = U


def get(name):
    with (ROOT / "data" / "apparatus" / "zhun" / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def olddata(name):
    with (U / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def box(v):
    return ",".join(str(round(u, 3)) for u in v)


def picture(k):
    assert k == "Z35"
    return np.asarray(Image.open(H / "witness.png"))


def querytiles():
    return dict(np.load(H / "print.npz", allow_pickle=False))


def standard():
    return np.load(H / "standard.npz", allow_pickle=False)["norm"].astype("float32") / 255.0


def table(name, V):
    with (U / name).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(V[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(V)


import pymupdf as fitz
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont

ZPDF = "WuZhun"
sys.path.insert(0, str(ROOT))
from khitan.sources import check_group


@lru_cache(maxsize=8)
def pdf(b):
    return fitz.open(inputs[b.replace("%20", "_")])


class Shape(BasePen):
    def __init__(self, g):
        super().__init__(g)
        self.main = []
        self.v = []

    def _moveTo(self, p):
        self.v = [p]

    def _lineTo(self, p):
        self.v.append(p)

    def _qCurveToOne(self, x, y):
        a = np.asarray(self.v[-1])
        b = np.asarray(x)
        c = np.asarray(y)
        for f in np.linspace(0.1, 1, 10):
            self.v.append(a * (1 - f) ** 2 + 2 * b * f * (1 - f) + c * f * f)

    def _closePath(self):
        self.main.append(np.array(self.v))


def render(font, j, N=64):
    gs = font.getGlyphSet()
    s = Shape(gs)
    gs[font.getGlyphName(j)].draw(s)
    if not len(s.main):
        return np.zeros((N, N), np.float32)
    lo = np.min(np.vstack(s.main), axis=0)
    hi = np.max(np.vstack(s.main), axis=0)
    k = 4
    mask = np.zeros((N * k, N * k), np.uint8)
    P = [np.rint(((v - lo) / np.maximum(1, hi - lo) * (N - 8) + 4) * k).astype("int32") for v in s.main]
    cv2.fillPoly(mask, P, 255)
    return cv2.resize(mask[::-1], (N, N), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


def zfont():
    return TTFont(io.BytesIO(pdf(ZPDF).extract_font(110)[-1]))


def zrows(show=False):
    f = pdf(ZPDF)
    Z = []
    j = 0
    mc = set()
    for i in range(27, 33):
        page = f[i]
        cuts = []
        V = []
        for l in page.get_texttrace():
            raw = "".join(chr(z[0]) for z in l["chars"]).strip()
            t = re.match(r"^(\d+)\.", raw)
            if t and l["chars"][0][2][1] > (380 if i == 27 else 10):
                cuts.append(
                    (round(next(u[2][1] for u in l["chars"] if chr(u[0]).isdigit())), int(t[1]))
                )
            if "Khitan" not in l["font"]:
                continue
            for c, gid, (x, y), bbox in l["chars"]:
                if c == 32 or i == 27 and y < 380:
                    continue
                assert c >= 0xE000 and c - 0xE000 + 6 == gid
                V.append((round(y), x, c, gid, bbox))
        rows = defaultdict(list)
        for v in sorted(V):
            rows[v[0]].append(v)
        for y, W in sorted(rows.items()):
            q = next((a for yy, a in cuts if abs(yy - y) < 2), None)
            if q:
                assert q == j + 1, (q, j)
                j = q
                o = 0
                row = 0
            row += 1
            px = None
            for yy, x, c, gid, bbox in W:
                o += 1
                mc.add(c)
                d = x - px if px is not None else 0
                tag = dict(
                    line=j,
                    pos=o,
                    pdf=i + 1,
                    row=row,
                    hex=f"{c:04X}",
                    gid=gid,
                    box=box(bbox),
                    dx=round(d, 3) if px is not None else "",
                    breakBefore=int(d > 12.8),
                )
                Z.append(tag)
                px = x
    assert j == 36
    table("zhun.tsv", Z)
    if show:
        print("N", len(Z), "types", len(mc), "rows", list(Counter(z["line"] for z in Z).values()))
        print(Counter([round(z["dx"], 1) for z in Z if z["dx"]]).most_common(15))
    return Z


def recover(log=False):
    d = pdf(ZPDF)
    z0 = olddata("zhun.tsv")
    L = defaultdict(list)
    for a in z0:
        x, y, w, h = map(float, a["box"].split(","))
        L[(int(a["pdf"]), int(a["line"]), int(a["row"]))].append((x, y, a))
    J = []
    count = Counter()
    for i in range(28, 34):
        pg = d[i - 1]
        for m in pg.get_image_info(xrefs=True):
            x, y, w, h = m["bbox"]
            if i == 28 and h < 380:
                continue
            dist, k = min((abs(V[0][1] - (y + h) * 0.5 + 4.0), j) for j, V in L.items() if j[0] == i)
            assert dist < 5.5, (dist, k, m["bbox"])
            L[k].append(
                (
                    x,
                    y,
                    dict(
                        line=k[1],
                        pos="",
                        pdf=i,
                        row=k[2],
                        hex="",
                        gid="",
                        box=box(m["bbox"]),
                        dx="",
                        breakBefore="",
                        image=m["xref"],
                    ),
                )
            )
    for k, V in sorted(L.items()):
        i, j, row = k
        p = None
        for x, y, z in sorted(V):
            count[j] += 1
            w = dict(
                line=j,
                place=count[j],
                pdf=i,
                row=row,
                oldPos=z["pos"],
                symbol=z["hex"] or ("img" + str(z["image"])),
                glyph=z["gid"],
                image=z.get("image", ""),
                box=z["box"],
                gap=round(x - p, 3) if p is not None else "",
            )
            p = float(z["box"].split(",")[2])
            J.append(w)
            if w["gap"] != "" and w["gap"] < -0.91 and log:
                print(w)
    table("zfinal.tsv", J)
    if log:
        print(len(J), list(count.values()))
    return J


@lru_cache(None)
def raster(k, N=64):
    d = pdf("WuZhun")
    z = d.extract_image(int(k))
    v = Image.open(io.BytesIO(z["image"])).convert("L")
    # actual drawing, including image masks
    if v.getextrema()[0] > 45 or v.getextrema()[1] < 185:
        raise ValueError(v.getextrema())
    a = 255 - np.asarray(v)
    u = (a > 70).astype("uint8")
    x, y, w, h = cv2.boundingRect(u)
    g = cv2.resize(a[y : y + h, x : x + w], (N - 8, N - 8), interpolation=cv2.INTER_CUBIC)
    return np.pad(g, 4).astype(np.float32) / 255


def retiles():
    f = zfont()
    V = olddata("zfinal.tsv")
    I = sorted(set(t["symbol"] for t in V))
    return {
        k: raster(int(k[3:])) if k.startswith("img") else render(f, int(k, 16) - 0xE000 + 6) for k in I
    }


def glyph(m, N=64):
    a = np.asarray(m["image"])
    a = a if m["mask"] else 255 - a
    b = (a > 65).astype("uint8")
    x, y, w, h = cv2.boundingRect(b)
    assert w > 0 and h > 0
    # fixed metrics leave a thin padding, compress to a common bounding rectangle.
    g = cv2.resize(a[y : y + h, x : x + w], (N - 8, N - 8), interpolation=cv2.INTER_AREA)
    g = np.pad(g, 4)
    u = g.astype("float32") / 255
    return u, (w, h)


def basic():
    zrows()
    recover()
    F = retiles()
    np.savez_compressed(H / "print.npz", **F)
    T = querytiles()
    assert T.keys() == F.keys() and all(np.allclose(T[k], F[k]) for k in T)
    f = pdf(ZPDF)
    ii = sorted(f[34].get_image_info(xrefs=True), key=lambda r: r["bbox"][1])
    assert len(ii) == 12 and all(r["width"] == 1501 and r["height"] == 131 for r in ii)
    plate = np.vstack(
        [
            np.asarray(Image.open(io.BytesIO(f.extract_image(r["xref"])["image"])).convert("L"))
            for r in ii
        ]
    )
    Image.fromarray(plate).save(H / "witness.png")
    assert np.array_equal(picture("Z35"), plate)
    a = olddata("zfinal.tsv")
    b = get("zfinal.tsv")
    assert a == b
    print("Verified PDF. All 1430 positions, 433 print images or outlines and 12 strips match.")


def refcheck():
    seen = None
    A = []
    c = 0
    for i, r in enumerate(get("zrefs.tsv")):
        key = (r["doc"], int(r["page"]))
        if key != seen:
            seen = key
            tiles = [u for u in pdf(key[0])[key[1] - 1].get_text("dict")["blocks"] if u["type"] == 1]
        z = tiles[int(r["image_index"])]
        pic = Image.open(io.BytesIO(z.get("mask") or z["image"])).convert("L")
        assert hashlib.sha256(str(pic.size).encode("ascii") + pic.tobytes()).hexdigest() == r["hash"], r
        x = glyph(dict(image=pic, mask=int(r["usemask"])))[0]
        assert x.shape == (64, 64)
        A.append(np.rint(255 * x).astype("uint8"))
        c += 1
    np.savez_compressed(H / "standard.npz", norm=np.stack(A))
    print("Reference glyphs reproduced", c)
    assert c == 4427


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "local" / "sources"
    inputs = check_group("large", folder)
    basic()
    refcheck()
