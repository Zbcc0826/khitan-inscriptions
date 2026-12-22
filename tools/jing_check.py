"""Audit the 1.36 conjecture. No translation, online access or training required."""

import json
import sys
from argparse import ArgumentParser
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from khitan.core import APP, DATA, LOCAL, SOURCES, read, require, write

HERE = DATA / "studies" / "jing"
ADDR = ("1.36", "9.30", "10.20", "14.20", "1.39", "25.15")
# Boxes in pixels of largest embedded image per page in N5319.
CROSS = {
    "Q23": (13, 634, 696, 656, 723),
    "C8": (10, 906, 790, 942, 835),
    "C16": (10, 602, 306, 643, 350),
}
REF = (1644, 1836, 1643)


def freeze():
    rows = read(APP / "zhun/zchosen.tsv")
    info = {r["addr"]: r for r in rows}
    require(len(info) == len(rows) == 1433, "incorrect number of cells")
    both = []
    for sym, no, sample in [("E59A", 1644, ADDR[:4]), ("E599", 1643, ADDR[4:])]:
        hit = [r for r in rows if r["symbol"] == sym]
        require([r["addr"] for r in hit] == list(sample), "incorrect position")
        require(all(r["old"] == str(no) and r["grade"] == "E" for r in hit), "label mismatch")
        both.append((sym, no, list(sample)))
    sim = read(HERE / "signtest.tsv")
    ctrl = read(HERE / "signctrl.tsv")
    keys = [(name, a) for name in ["gradient", "cnn"] for a in ADDR]
    for d in sim, ctrl:
        require([(r["method"], r["position"]) for r in d] == keys, "coverage")
    for v, c in zip(sim, ctrl):
        if v["position"] == "1.36":
            require(
                min(float(v[t]) for t in ADDR[1:4]) > max(float(v[t]) for t in ADDR[4:]), "separation"
            )
            require(
                c["n"] == c["capital_beats_other"] == "81" and c["nearest3"].split()[0] == "14.20",
                "review registered change",
            )
    return {
        "tokens": both,
        "images": len(rows),
        "target": "1.36",
        "nearest": "14.20",
        "status": "graphic comparison only",
    }


def small():
    from khitan.database import load_layer

    d = {(r["doc"], r["edition"], r["slot"]): r["num"] for r in load_layer("extended")}
    marks = [
        ("Hu", 37, 29, "334-303 006-140 334-131"),
        ("Hu", 13, 18, "162-067-345 334-303-140"),
        ("Gao", 23, 21, "092-236 334-303-140"),
        ("Xu", 8, 14, "244-018 334-262"),
        ("Xu", 46, 9, "244-018 334-262"),
    ]
    for name, line, p, sp in marks:
        require([d[name, str(line), str(p + k)] for k in range(len(sp.split()))] == sp.split(), name)
    return marks


def independent(zl, z, source, transform):
    import numpy as np

    # reevaluate without testing the printed glyph to place each cut
    g = zl.light(source)
    info = {r["addr"]: r for r in z}
    grid = [("loose", 0, 0.95), ("spacing", 0.65, 2.8), ("wide", 0.75, 2.8)]
    grid += [("valley", m, p) for m in (0.45, 0.55, 0.65) for p in (0.12, 0.25, 0.4)]
    results = []
    for key, m, prom in grid:
        loc = []
        cuts = []
        for j in range(1, 37):
            a, b = zl.bounds(j)
            image = zl.strip(j, g)
            cnt = sum(int(r["line"]) == j for r in z)
            pitch = (b - a) / cnt
            p = image.sum(1)
            q = zl.gaussian_filter1d(p, 0.85)
            val = (
                zl.find_peaks(
                    -q[a:b],
                    distance=round(pitch * m) if m else 11,
                    prominence=prom if key != "valley" else 1,
                )[0]
                + a
            )
            if key == "valley":
                val = val[q[val] < prom * np.percentile(q[a:b], 90)]
            edges = np.r_[a, val, b]
            for i, k in zip(edges, edges[1:]):
                if k - i < 7 or k - i > 65:
                    continue
                ii = np.where(p[i:k] >= 3)[0] + i
                if len(ii) < 5:
                    continue
                cuts.append(zl.mass(image[i:k])[0])
                loc.append([j, np.mean(ii), i, k])

        def ix(r):
            return int(
                np.argmin(
                    [abs(l - int(r["line"])) * 2500 + abs(y - float(r["y"])) for l, y, i, k in loc]
                )
            )

        def addr(t):
            return min(
                z, key=lambda r: abs(float(r["y"]) - loc[t][1]) + abs(int(r["line"]) - loc[t][0]) * 2500
            )["addr"]

        ji = [ix(info[r]) for r in ADDR]
        found = [loc[r][2] <= float(info[v]["y"]) < loc[r][3] for r, v in zip(ji, ADDR)]
        for method, x in transform(cuts).items():
            base = dict(
                segmentation=key,
                spacing=m,
                prominence_or_rel_max=prom,
                method=method,
                crops=len(cuts),
                hits="".join(str(int(k)) for k in found),
                crop="-".join(map(str, loc[ji[0]][2:])),
            )
            if not all(found) or len(set(ji)) < 6:
                results.append(
                    dict(
                        **base,
                        nearest="-",
                        best_capital_rank="-",
                        capital_avg="-",
                        xi_avg="-",
                        all_three="-",
                    )
                )
                continue
            sim = x @ x[ji[0]]
            sim[ji[0]] = -np.inf
            sec = sim[ji[1:]]
            results.append(
                dict(
                    **base,
                    nearest=addr(sim.argmax()),
                    best_capital_rank=int((sim > max(sec[:3])).sum() + 1),
                    capital_avg=round(float(sec[:3].mean()), 4),
                    xi_avg=round(float(sec[3:].mean()), 4),
                    all_three=int(min(sec[:3]) > max(sec[3:])),
                )
            )
    return results


def images(with_cnn=False):
    import io

    import cv2
    import numpy as np
    import pymupdf
    from PIL import Image, ImageDraw

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import zhun_vision as zl

    from khitan.sources import check_group

    check_group("large")
    z = read(APP / "zhun/zchosen.tsv")
    source = zl.picture("Z35")
    light = zl.light(source)
    index = {t["addr"]: j for j, t in enumerate(z)}
    refs = [index[t] for t in ADDR]
    sample = [zl.inkat(light, r) for r in z]
    additional = []
    crops = {}
    for a in ADDR:
        t = z[index[a]]
        crops[a] = zl.strip(int(t["line"]), source)[int(t["top"]) : int(t["bottom"])]
    with pymupdf.open(SOURCES / "Un5319-KhitanLargeScriptEncoding.pdf") as f:
        for key, (page, x, y, u, v) in CROSS.items():
            t = max(f[page - 1].get_image_info(xrefs=True), key=lambda r: r["width"])
            im = np.asarray(Image.open(io.BytesIO(f.extract_image(t["xref"])["image"])).convert("L"))
            require(im.shape == {13: (1388, 1267), 10: (1241, 1270)}[page], "unexpected size")
            crops[key] = im[y:v, x:u]
            additional.append(zl.mass(zl.light(im)[y:v, x:u])[0])
    out = LOCAL / "jing"
    out.mkdir(exist_ok=True, parents=True)
    montage = Image.new("L", (3 * 206, 3 * 212), 240)
    dr = ImageDraw.Draw(montage)
    for idx, (key, a) in enumerate(crops.items()):
        x, y = idx % 3 * 206, idx // 3 * 212
        tile = Image.fromarray(a)
        k = min(184 // tile.width, 177 // tile.height)
        tile = tile.resize((tile.width * k, tile.height * k), Image.Resampling.NEAREST)
        montage.paste(tile, (x + 103 - tile.width // 2, y + 96 - tile.height // 2))
        dr.text((x + 103, y + 200), key, fill=0, anchor="mm")
    montage.save(out / "compare.png")
    b = source.astype(np.float32)
    u = b - 0.7 * cv2.GaussianBlur(b, (43, 43), 8) - 32
    variants = []
    for adr in ADDR:
        t = z[index[adr]]
        a = int(t["top"])
        b = int(t["bottom"])
        l = int(t["line"])
        patches = {d: zl.strip(l, np.clip((u - d) / 90, 0, 1), 18) for d in (-14, 0, 14)}
        for dx, lo, hi, d in product((-2, 0, 2), (-2, 0, 2), (-2, 0, 2), (-14, 0, 14)):
            variants.append(zl.mass(patches[d][a + lo : b + hi, 2 + dx : 34 + dx])[0])

    def gradient(batch):
        return zl.transform(batch)

    funcs = {"gradient": gradient}
    if with_cnn:
        require(
            (Path(__file__).resolve().parent / "shape/hantrain.py").exists(),
            "CNN needs the optional shape experiment. Use --images for gradients.",
        )
        sys.path.insert(0, str(Path(__file__).resolve().parent / "shape"))
        from hantrain import canon, embed, load

        _, net = load()

        def cnn(batch):
            return embed(net, np.stack([canon(u * 255) for u in batch]))

        funcs["cnn"] = cnn
    scores = []
    trials = []
    for method, fun in funcs.items():
        x = fun(sample + additional)
        sims = x[refs] @ x.T
        tests = fun(variants).reshape(len(ADDR), 81, x.shape[-1])
        mag = tests @ x[refs].T
        std = fun([zl.mass(u)[0] for u in zl.standard()[:2218]])
        rank = tests @ std.T
        for j, addr in enumerate(ADDR):
            b = sims[j].copy()
            b[refs[j]] = -np.inf
            nn = np.argsort(-b[: len(z)])
            match = [i for i in range(4) if i != j]
            other = [i for i in (4, 5) if i != j]
            idx = match + other
            pair = mag[j][:, idx].argmax(1) < len(match)
            gap = mag[j][:, match].mean(1) > mag[j][:, other].mean(1)
            trials.append(
                dict(
                    method=method,
                    position=addr,
                    nearest3=" ".join(z[i]["addr"] for i in nn[:3]),
                    rank_same=min(
                        int(np.where(nn == refs[m])[0][0]) + 1 for m in (match if j < 4 else other)
                    ),
                    near_capital_sum=int(pair.sum()),
                    capital_beats_other=int(gap.sum()),
                    A1644_beats_A1643=int((rank[j, :, 1643] > rank[j, :, 1642]).sum()),
                    A1836_beats_A1643=int((rank[j, :, 1835] > rank[j, :, 1642]).sum()),
                    n=len(pair),
                )
            )
            allidx = refs + list(range(len(z), len(x)))
            scores.append(
                dict(
                    method=method,
                    position=addr,
                    **{
                        v: round(float(b[t]), 4) if j != m else "-"
                        for m, (v, t) in enumerate(zip(list(ADDR) + list(CROSS), allidx))
                    },
                    **{"A" + str(n): round(float(rank[j, 40, n - 1]), 4) for n in REF},
                )
            )
    cuts = independent(zl, z, source, lambda batch: {key: fn(batch) for key, fn in funcs.items()})
    report = {}
    for file, data in [("signtest.tsv", scores), ("signctrl.tsv", trials), ("recut.tsv", cuts)]:
        write(out / file, data)
        expected = [r for r in read(HERE / file) if r["method"] in funcs]
        actual = read(out / file)
        changes = [
            (r["method"], r.get("position", r.get("crop")), k)
            for r, t in zip(expected, actual, strict=True)
            for k in r
            if r[k] != t[k]
        ]
        report[file] = changes
    return report


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--small", action="store_true", help="check five spellings in the extended layer"
    )
    parser.add_argument(
        "--images",
        action="store_true",
        help="redo gradient analysis with large-script sources and local/zhun",
    )
    parser.add_argument("--cnn", action="store_true", help="also run the optional Han image model")
    args = parser.parse_args()
    result = freeze()
    if args.small:
        result["small"] = small()
    if args.images or args.cnn:
        result["diff"] = images(args.cnn)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if any(result.get("diff", {}).values()):
        raise SystemExit("Numerical differences. Inspect local/jing before drawing conclusions.")


if __name__ == "__main__":
    main()
