"""Large-script diagnostics on the printed edition and separately aligned actual stone."""

import csv
import sys
from collections import Counter

import numpy as np
from hanadapt import altload
from hanbench import read, stats, unit
from hanc import ROOT, D
from hantrain import canon, embed, load
from PIL import Image

LTEST = {
    1: "一",
    2: "二",
    51: "時",
    91: "歲",
    188: "正",
    223: "百",
    409: "五",
    508: "五",
    547: "大",
    795: "蛇",
    888: "國",
    953: "山",
    996: "七",
    1045: "名",
    1186: "人",
    1313: "全",
    1390: "蛇",
    1406: "年",
    1434: "子",
    1632: "印",
    1692: "元",
    1741: "祖",
    1751: "龍",
    1898: "牛",
    1902: "狗",
    1910: "羊",
    2022: "九",
    2176: "事",
}


def bigrows():
    return read(ROOT / "data/apparatus/zhun/zchosen.tsv")


def getink():
    sys.path.insert(0, str(ROOT / "tools"))
    import zhun_vision as zl

    im = np.asarray(Image.open(ROOT / "local/zhun/witness.png"))
    l = zl.light(im)
    Z = bigrows()
    rub = np.stack([canon(zl.inkat(l, t) * 255) for t in Z])
    aux = np.load(ROOT / "local/zhun/standard.npz")["norm"]
    aux = np.stack([canon(z) for z in aux])
    a = np.load(ROOT / "local/zhun/print.npz")
    pt = np.stack(
        [canon(a[t["symbol"]] * 255) if t["symbol"] in a else np.zeros((40, 40), "uint8") for t in Z]
    )
    assert pt.max() == 255 and np.sum(pt.max((1, 2)) > 0) == 1430
    print(aux.shape, rub.shape, pt.shape)
    np.savez_compressed(D / "kls.npz", aux=aux, ink=rub, pt=pt)


def fullrun():
    getink()
    arr = np.load(D / "kls.npz")
    hist = np.load(D / "historical.npz")
    syms, net = load()
    out = {}
    sy2, net2 = altload("DX")
    info = np.load(D / "hv.npz")
    zh, zv = info["zh"], unit(info["zv"].mean(0))
    out["zh"] = zh
    out["zv"] = zv
    # word types from two ancient rubbings, equal frequency by letter
    for e, alt in [(net, ""), (net2, "2")]:
        index = []
        for tag in ["aux", "ink", "pt"]:
            out[tag + alt] = embed(e, arr[tag])
        if alt:
            zi = np.load(D / "zhtrain.npz")["images"]
            out["zv" + alt] = unit(np.mean([embed(e, x) for x in zi], 0))
        obs = unit(np.mean([embed(e, x) for x in hist["imgs"]], 0))
        out["zink" + alt] = obs
        index = [np.flatnonzero(hist["chs"] == ch) for ch in zh]
        out["nobs"] = np.array([len(id) for id in index])
        out["zhist" + alt] = unit(
            np.array(
                [obs[id, :].mean(0) if len(id) else np.zeros(obs.shape[1], np.float32) for id in index]
            )
        )
    np.savez_compressed(D / "big.npz", **out)


def ordered(z):
    return list(dict.fromkeys(z))


def testbig(tag=""):
    q = np.load(D / "big.npz")
    zv = q["zv" + tag]
    zh = "".join(q["zh"].tolist())
    aux = q["aux" + tag][:2218]
    z = bigrows()
    for typ in ("aux", "pt", "ink"):
        mat = []
        labels = []
        for ident, label in LTEST.items():
            if label not in zh:
                continue
            jj = [j for j, t in enumerate(z) if str(ident) == t["old"] and t["grade"] == "E"]
            if typ != "aux" and not jj:
                continue
            vector = aux[ident - 1] if typ == "aux" else unit(q[typ + tag][jj].mean(0))
            mat.append(vector)
            labels.append(label)
        uniq = ordered(labels)
        labels = np.array(labels)
        a = unit(np.array([np.array(mat)[labels == ch].mean(0) for ch in uniq]))
        ix = [zh.index(ch) for ch in uniq]
        scores = a @ zv.T
        mc = scores[:, ix]
        stats(mc, typ + tag)
        print(
            " ".join(
                ch + ">" + zh[w.argmax()] + "/" + str(int((w > w[zh.index(ch)]).sum() + 1))
                for ch, w in zip(uniq, scores)
            )
        )
        keep = [i for i, ch in enumerate(uniq) if q["nobs"][zh.index(ch)]]
        if keep:
            ha = q["zhist" + tag][np.array(ix)[keep]]
            b = a[keep] @ ha.T
            stats(b, typ + tag + " => rubbing")
            print(
                "subset", "".join(uniq[i] for i in keep), " ".join(uniq[keep[x]] for x in b.argmax(1))
            )


def scan():
    b = dict(np.load(D / "big.npz"))
    z = bigrows()
    zh = "".join(b["zh"].tolist())
    info = []
    for n, ct in Counter(int(row["old"]) for row in z if row["grade"] == "E").most_common():
        rows = [i for i, t in enumerate(z) if str(n) == t["old"] and t["grade"] == "E"]
        scores = [
            (
                b["aux" + s][n - 1] @ b["zv" + s].T,
                unit(b["pt" + s][rows].mean(0)) @ b["zv" + s].T,
                unit(b["ink" + s][rows].mean(0)) @ b["zv" + s].T,
            )
            for s in ("", "2")
        ]
        p = np.stack([arr for sub in scores for arr in sub])
        m = p.mean(0)
        i = m.argmax()
        entry = dict(
            A=n,
            n=ct,
            label=zh[i],
            score=round(float(m[i]), 3),
            votes=int((p.argmax(1) == i).sum()),
            pct=round(float(np.percentile(p[:, i], 10)), 2),
            top="".join(zh[j] for j in m.argsort()[:-7:-1]),
            loc=" ".join(z[j]["addr"] for j in rows),
        )
        info.append(entry)
    info.sort(key=lambda q: -q["score"])
    with (D / "zhunSearch.tsv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=info[0], delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(info)
    for r in info[:22]:
        print(r["A"], r["n"], r["label"], r["score"], r["votes"], r["top"])


if __name__ == "__main__":
    if "prep" in sys.argv:
        fullrun()
    for q in ("", "2"):
        testbig(q)
    scan()
