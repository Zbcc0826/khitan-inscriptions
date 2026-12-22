"""Recompute image alignment, all possible single gaps and the deletion controls offline."""

import csv
import itertools
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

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


from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks

TOP = np.array(
    [
        1387,
        1350,
        1317,
        1284,
        1253,
        1221,
        1189,
        1154,
        1117,
        1084,
        1049,
        1013,
        977,
        942,
        908,
        872,
        839,
        803,
        767,
        733,
        698,
        662,
        631,
        594,
        562,
        529,
        499,
        465,
        431,
        397,
        363,
        327,
        294,
        258,
        222,
        149,
    ]
)
MID = np.array(
    [
        1379,
        1345,
        1312,
        1280,
        1248,
        1216,
        1183,
        1149,
        1113,
        1078,
        1042,
        1006,
        972,
        937,
        901,
        867,
        833,
        801,
        764,
        730,
        696,
        661,
        627,
        593,
        560,
        527,
        492,
        461,
        425,
        391,
        355,
        323,
        288,
        252,
        215,
        145,
    ]
)
BOT = np.array(
    [
        1374,
        1342,
        1308,
        1276,
        1243,
        1209,
        1178,
        1142,
        1108,
        1074,
        1037,
        1000,
        966,
        930,
        895,
        863,
        830,
        797,
        760,
        725,
        689,
        656,
        624,
        590,
        557,
        521,
        486,
        454,
        418,
        381,
        348,
        313,
        278,
        241,
        205,
        128,
    ]
)


def xline(j, y):
    v = j - 1
    t = np.array([-100, 185, 755, 1345, 1600])
    k = np.array([TOP[v] + 3, TOP[v], MID[v], BOT[v], BOT[v] - 3])
    if j == 36:
        t = np.array([680, 790, 1010, 1210, 1500])
        k = np.array([147, 145, 137, 130, 126])
    return np.interp(y, t, k)


def strip(j, a, half=16):
    y = np.arange(len(a))
    x = np.rint(xline(j, y)).astype(int)
    return a[y[:, None], x[:, None] + np.arange(-half, half)]


def light(g):
    b = g.astype(np.float32)
    c = cv2.GaussianBlur(b, (43, 43), 8)
    return np.clip((b - 0.7 * c - 32) / 90, 0, 1)


def ref(J=None):
    if J is None:
        J = get("zfinal.tsv")
    return {j: [z for z in J if int(z["line"]) == j] for j in range(1, 37)}


def bounds(j):
    if j == 1:
        return 75, 1214
    if j == 28:
        return 83, 984
    if j == 35:
        return 83, 888
    if j == 36:
        return 692, 1481
    return (
        78 if j <= 3 else 82 if j <= 8 else 83,
        1491 if j <= 2 else 1488 if j <= 5 else 1483 if j <= 9 else 1480,
    )


def mass(q):
    # centre and reframe
    p = np.float32(q)
    h, w = p.shape
    p = p.copy()
    p[:, :3] *= [0.15, 0.47, 0.78]
    p[:, -3:] *= [0.78, 0.47, 0.15]
    xsum = p.sum(0)
    ysum = p.sum(1)

    def bb(s, frac):
        v = s.cumsum()
        u = np.flatnonzero((v >= frac * v[-1]) & (v - s <= (1 - frac) * v[-1]))
        if not len(u):
            return 0, len(s)
        return u[0], u[-1] + 1

    x, u = bb(xsum, 0.015)
    y, v = bb(ysum, 0.012)
    re = cv2.resize(p[y:v, x:u], (27, 27), interpolation=cv2.INTER_AREA)
    return np.pad(re, 3), y, v, x, u


def transform(L):
    # HOG-like features evaluated in batches
    g = np.stack([cv2.GaussianBlur(m, (7, 7), 1.25) for m in L])
    gx = np.gradient(g, axis=2)
    gy = np.gradient(g, axis=1)

    def norm(b):
        z = b.reshape(len(L), -1)
        return z / np.maximum(np.linalg.norm(z, axis=1, keepdims=True), 1.0e-5)

    def blocks(a, b):
        return np.stack(
            [
                cv2.resize(cv2.GaussianBlur(q, (11, 11), b), (8, 8), interpolation=cv2.INTER_LINEAR)
                for q in a
            ]
        )

    d = blocks(g, 1)
    base = norm(d - d.mean((1, 2), keepdims=True))
    p = np.hypot(gx, gy)
    t = np.stack(
        [
            blocks(
                np.maximum(
                    gx * np.cos(a).astype("float32") + gy * np.sin(a).astype("float32") - 0.55 * p, 0
                ),
                2.1,
            )
            for a in np.arange(8) * np.pi / 4
        ],
        axis=1,
    )
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 0.035)
    return np.hstack([norm(t) * np.sqrt(0.59), base * np.sqrt(0.41)]).astype("float32")


def candidates(j, t, b, ss=0.95, mod=0):
    # Account for blank separators by measuring each segment's length on a compressed coordinate axis
    lo, hi = b
    q = gaussian_filter1d(t, 1.35)
    z = gaussian_filter1d(t, 3.4)
    v = find_peaks(-q, distance=7, prominence=0.22)[0]
    v = np.r_[lo, v[(v > lo + 10) & (v < hi - 10)], hi]
    pos = np.cumsum(np.clip((z - 0.7) * 1.8, 0.025, 1))
    price = np.clip((q[v] + 0.20 * z[v]) * 0.185, 0, 2.0) ** 1.15
    price[[0, -1]] = 0
    if j == 28:
        v = np.unique(np.r_[v, 789])
        price = np.clip((q[v] + 0.20 * z[v]) * 0.185, 0, 2.0) ** 1.15
        price[[0, -1]] = 0
    return v, pos, price


def prep(j, I, Z, T):
    lightimg = light(I)
    P = strip(j, lightimg)
    if j == 28:
        P[675:913] = 0  # blank run between the phrase and the final two shapes
    t = P[:, 3:-3].sum(1)
    b = bounds(j)
    v, pos, price = candidates(j, t, b)
    L = pos[v[-1]] - pos[v[0]]
    typ = L / len(Z)
    links = defaultdict(list)
    segments = []
    F = []
    deltas = []
    for r, end in enumerate(v):
        for l, start in enumerate(v[:r]):
            d = (pos[end] - pos[start]) / typ
            if not (0.39 < d < 1.92) or end - start < 12:
                continue
            if j == 28 and start < 605 and end > 900:
                continue
            g, y, h, x, w = mass(P[start:end])
            if h - y < 9 or w - x < 6 or h - y > typ * 1.88:
                continue
            k = len(segments)
            segments.append((l, r, start + y, start + h, x, w))
            F.append(g)
            cost = price[r] + ((d - 1) / 0.45) ** 2 * 0.50
            deltas.append(cost)
            links[r].append(k)
    samples = transform(F)
    targets = transform([mass(T[q["symbol"]])[0] for q in Z])
    scores = targets @ samples.T
    return v, pos, segments, np.array(deltas), scores


def path(j, Z, U0, scale=5.9, tilt=0.0, forced=None):
    v, pos, segments, cost, scores = U0
    n = len(Z)
    if forced is None:
        forced = {}
    matrix = np.array(segments)
    l, r = matrix[:, :2].T
    D = np.full((n + 1, len(v)), -1e9, dtype=float)
    D[0, 0] = 0
    C = np.full((n + 1, len(v)), -1, dtype=int)
    if tilt:
        vals = (pos[v[r]] - pos[v[0]]) / (pos[v[-1]] - pos[v[0]]) * n
    for i in range(1, n + 1):
        val = D[i - 1, l] - cost + scale * (scores[i - 1] - 0.35)
        if tilt:
            val -= tilt * abs(vals - i) ** 2
        if i in forced:
            t = forced[i]
            val = val.copy()
            val[(v[l] > t) | (v[r] <= t)] -= 1e5
        np.maximum.at(D[i], r, val)
        good = D[i, r] == val
        C[i, r[good]] = np.nonzero(good)[0]
    idx = len(v) - 1
    out = []
    if D[n, idx] < -2e7:
        raise RuntimeError((j, "no path"))
    for i in range(n, 0, -1):
        k = C[i, idx]
        assert k >= 0
        p, r1, a, b, c, d = segments[k]
        q = Z[i - 1]
        out.append(
            dict(
                line=j,
                pos=i,
                symbol=q["symbol"],
                x=round(xline(j, (a + b) * 0.5) + float(c + d) * 0.5 - 16, 2),
                y=round((a + b) * 0.5, 2),
                top=a,
                bottom=b,
                lo=v[p],
                hi=v[r1],
                score=round(float(scores[i - 1, k]), 5),
                cost=round(cost[k], 3),
                k=k,
            )
        )
        idx = p
    return out[::-1], D[n, -1]


def data(j):
    s = np.load(U / f"fit{j:02}.npz", allow_pickle=False)
    return [a.tolist() if i == 2 else a for i, a in enumerate(s.values())]


def skip(p, scl=5.9, hide=-1):
    v, pos, seg, c, S = p
    k = np.array(seg)
    a = k[:, 0]
    b = k[:, 1]
    if hide >= 0:
        S = np.delete(S, hide, axis=0)
    n = len(S)
    w = len(v)
    sc = scl * (S - 0.35) - c[None, :]
    left = np.zeros((n + 1, w)) - 1e7
    right = left.copy()
    left[0, 0] = 0
    right[n, -1] = 0
    for i in range(1, n + 1):
        np.maximum.at(left[i], b, left[i - 1, a] + sc[i - 1])
        np.maximum.at(right[-i - 1], a, right[-i, b] + sc[-i])
    R = left[:, a] + right[:, b] - c[None, :]
    top = R.argmax(axis=1)
    assert abs(left[-1, -1] - right[0, 0]) < 1e-5 or min(left[-1, -1], right[0, 0]) < -1e6
    D = R[np.arange(n + 1), top] - left[-1, -1]
    return D, top


def prep2(j, I, Z, T):
    P = strip(j, light(I))
    lo, hi = bounds(j)
    t = P[:, 3:-3].sum(1)
    q = gaussian_filter1d(t, 1.16)
    z = gaussian_filter1d(t, 3.0)
    # Allow wide gaps between separately arranged groups. Do not score damaged points inside whitespace.
    m = z < 1.47
    cutoff = []
    for k in np.split(np.where(m)[0], np.where(np.diff(np.where(m)[0]) > 1)[0] + 1):
        if len(k) >= 14:
            cutoff.append((k[0], k[-1]))
    if j == 28:
        cutoff.append((675, 913))
    for a, b in cutoff:
        P[a:b, :] = 0
    t = P[:, 3:-3].sum(1)
    q = gaussian_filter1d(t, 1.14)
    z = gaussian_filter1d(t, 3.0)
    v = find_peaks(-q, distance=5, prominence=0.095)[0]
    v = np.unique(np.r_[lo, v[(v > lo + 6) & (v < hi - 6)], hi]).astype(int)
    pos = np.cumsum(np.clip((z - 0.65) * 2.0, 0.002, 1))
    price = np.clip((q[v] + 0.08 * z[v]) * 0.16, 0, 1.5) ** 1.2
    price[[0, -1]] = 0
    typ = (pos[hi] - pos[lo]) / len(Z)
    segments = []
    F = []
    deltas = []
    for r, end in enumerate(v):
        for l in range(r):
            start = v[l]
            d = (pos[end] - pos[start]) / typ
            if not (0.07 < d < 2.0) or end - start < 6:
                continue
            g, y, h, x, w = mass(P[start:end])
            if h - y < 3 or w - x < 5 or h - y > typ * 1.9:
                continue
            ink = P[start + y : start + h, x:w]
            if ink.sum() < 14:
                continue
            # Estimate plausibility of a single horizontal stroke, e.g. A1 was cut as a heavy black block.
            cost = price[r] + max(0.0, abs(d - 1.0) - 0.25) ** 2 * 1.72
            segments.append((l, r, start + y, start + h, x, w))
            F.append(g)
            deltas.append(cost)
    samples = transform(F)
    targets = transform([mass(T[q["symbol"]])[0] for q in Z])
    scores = targets @ samples.T
    cases = np.array(segments)
    dw = cases[:, 5] - cases[:, 4]
    dh = cases[:, 3] - cases[:, 2]
    for i, r in enumerate(Z):
        if r["symbol"] == "E00C":
            scores[i, :] = (
                np.minimum(0.95, dw / dh * 0.34) - 0.3 * (dw < 12) + np.maximum(0, 0.8 - dh / 13) * 0.15
            )
        else:
            scores[i, :] -= 0.18 * (dh < 10) + 0.22 * (dh < 7)
    return v, pos, segments, np.array(deltas), scores


def extra(j, Z, U0, i):
    s = list(U0)
    s[-1] = np.insert(s[-1], i, np.full(s[-1].shape[1], 0.35, dtype=float), axis=0)
    z = Z[:i] + [dict(symbol="unread")] + Z[i:]
    return path(j, z, s)[0]


def alt(j):
    s = np.load(U / f"alt{j:02}.npz", allow_pickle=False)
    return [a.tolist() if i == 2 else a for i, a in enumerate(s.values())]


INS = {15: 0, 20: 0, 34: 13}


def chosen(j):
    return data(j) if j == 7 else alt(j)


def decoding(j, scl=5.9, force=None, ins=INS):
    p = chosen(j)
    z = ref()[j]
    i = ins.get(j)
    if i is not None:
        p[-1] = np.insert(p[-1], i, np.full(p[-1].shape[1], 0.35, dtype=float), axis=0)
        z = z[:i] + [dict(symbol="unread")] + z[i:]
    return path(j, z, p, scl, forced=force)[0]


def stream():
    G = {q["symbol"]: q for q in get("zglyph.tsv")}
    W = []
    for j in range(1, 37):
        L = [decoding(j, t) for t in (5.9, 3.8, 9.0)]
        i = 0
        for q, r, s in zip(*L):
            sym = q["symbol"]
            exist = sym != "unread"
            i += exist
            g = G[sym] if exist else dict(old=0, grade="?")
            w = dict(q)
            w["stable"] = int(max(abs(q["y"] - v["y"]) for v in [r, s]) < 6.0)
            w["old"] = int(g["old"])
            w["grade"] = g["grade"]
            w["addr"] = str(j) + "." + str(i) + ("" if exist else "+")
            w["print"] = i if exist else "-"
            W.append(w)
    table("zchosen.tsv", W)
    return W


def inkat(L, t):
    a, b = int(t["top"]), int(t["bottom"])
    return mass(strip(int(t["line"]), L)[a:b])[0]


def loadref():
    Z = olddata("zchosen.tsv")
    L = light(picture("Z35"))
    X = standard()
    return Z, [inkat(L, t) for t in Z], [mass(g)[0] for g in X[:2218]], [mass(g)[0] for g in X[2218:]]


def atlas():
    Z, Obs, A, B = loadref()
    M = transform(Obs)
    X = transform(A)
    Y = transform(B)
    P = M @ X.T
    Q = M @ Y.T
    R = M @ M.T
    EX = [i for i, t in enumerate(Z) if t["grade"] == "?"]
    R[:, EX] = -8.0
    allout = []
    for i, t in enumerate(Z):
        R[i, i] = -8.0
        if i in EX:
            continue
        n = int(t["old"]) - 1
        w = P[i]
        for s in [""]:
            allout.append(
                dict(
                    addr=t["addr"],
                    line=t["line"],
                    sym=t["symbol"],
                    grade=t["grade"],
                    old=n + 1,
                    best=w.argmax() + 1,
                    at=int((w > w[n]).sum()) + 1,
                    score=round(w[n], 5),
                    q=round(w.max(), 5),
                    margin=round(np.sort(w)[-1] - np.sort(w)[-2], 5),
                    near=Z[R[i].argmax()]["addr"],
                    nearA=Z[R[i].argmax()]["old"],
                    nearScore=round(R[i].max(), 5),
                )
            )
    table("zmatchout.tsv", allout)
    for y in [0.0, 0.72, 0.78, 0.8, 0.82, 0.85]:
        u = [t for t in allout if t["grade"] == "E" and t["q"] >= y]
        print(y, len(u), [(int(k), sum(t["at"] <= k for t in u)) for k in [1, 3, 5, 10, 25, 50]])
    rows = []
    W = 83
    H0 = 83
    p = Image.new("L", (W * 12, H0 * len(EX) * 3), 249)
    d = ImageDraw.Draw(p)
    for ix, i in enumerate(EX):
        for k, (seq, N) in enumerate([(R, Obs), (P, A), (Q, B)]):
            y = H0 * (3 * ix + k)
            for j, t in enumerate([-1] + list(np.argsort(-seq[i])[:25])):
                score = round(float(seq[i, t]), 5)
                code = ["Z", "A", "B"][k]
                if j == 0:
                    lab = Z[i]["addr"]
                    g = Obs[i]
                else:
                    lab = "A" + str(Z[t]["old"]) if k == 0 else code + str(t + 1)
                    g = N[t]
                    rows.append(
                        dict(
                            addr=Z[i]["addr"],
                            src=code,
                            rank=j,
                            no=Z[t]["old"] if k == 0 else t + 1,
                            target=Z[t]["addr"] if k == 0 else "",
                            score=score,
                        )
                    )
                if j > 11:
                    continue
                x = W * j
                d.text((x + 2, y), lab + (f" {score:.3f}" if j else ""), fill=13)
                p.paste(
                    Image.fromarray(np.uint8(np.clip(1 - g, 0, 1) * 255)).resize((66, 66)),
                    (x + 3, y + 15),
                )
    p.save(V / "zdrop.png")
    table("zdrop.tsv", rows)


def stats(W, out=None):
    Z = [q for q in W if q["grade"] != "?"]
    A = [j for j, q in enumerate(Z) if q["grade"] == "E"]
    K = Counter(q["symbol"] for q in Z if q["grade"] == "E")
    I = picture("Z35")
    L = light(I)
    C = [inkat(L, t) for t in Z]
    X = transform(C)
    B = X @ X.T
    H = K.copy()
    H.update(["extra"])
    np.fill_diagonal(B, -1)
    D = []
    for k in A:
        q = Z[k]
        s = q["symbol"]
        r = B[k]
        z = np.argsort(-r)
        near = Z[z[0]]
        score = r[z[0]]
        hit = near["symbol"] == s
        other = next(i for i in z if Z[i]["symbol"] != near["symbol"])
        double = int(
            k + 1 < len(Z)
            and z[0] + 1 < len(Z)
            and Z[k + 1]["symbol"] == Z[z[0] + 1]["symbol"]
            and q["line"] == Z[k + 1]["line"]
            and near["line"] == Z[z[0] + 1]["line"]
        )
        D.append(
            dict(
                addr=q["addr"],
                symbol=s,
                old=q["old"],
                n=K[s],
                near=near["addr"],
                nearSym=near["symbol"],
                top=near["old"],
                agree=int(hit),
                score=round(float(score), 5),
                margin=round(float(score - r[other]), 5),
                top2=Z[z[1]]["old"],
                sameNext=double,
                top3=sum(Z[i]["symbol"] == s for i in z[:3]),
                count5=sum(Z[i]["symbol"] == near["symbol"] for i in z[:5]),
            )
        )
    for n in [1, 2, 3, 6]:
        a = [t for t in D if t["n"] >= n]
        print(
            "n",
            n,
            len(a),
            "agree",
            sum(t["agree"] for t in a),
            "top3",
            sum(t["top3"] > 0 for t in a),
            "same next",
            sum(t["sameNext"] for t in a),
            sum(t["agree"] * t["sameNext"] for t in a),
        )
    for n in [0.84, 0.86, 0.87, 0.89]:
        a = [t for t in D if t["score"] >= n]
        print(
            "n",
            n,
            len(a),
            "agree",
            sum(t["agree"] for t in a),
            "2/5",
            [
                (
                    k,
                    len([u for u in a if u["count5"] >= k]),
                    sum(u["agree"] for u in a if u["count5"] >= k),
                )
                for k in [2, 3]
            ],
        )
    for n in [976, 2094, 554, 1472, 806, 1929]:
        print(
            "n",
            n,
            "→",
            " ".join(t["addr"] + " " + t["top"] + "/%d" % (t["top3"]) for t in D if t["old"] == str(n)),
        )
    table("zjack.tsv", D)


def robust():
    D = olddata("zchosen.tsv")
    Z = [q for q in D if q["grade"] != "?"]
    W = [q for q in D if q["grade"] == "?"]
    I = picture("Z35")
    L = light(I)
    C = [inkat(L, t) for t in Z]
    Y = transform(C)
    F = []
    meta = []
    for v in W:
        a = int(v["top"])
        b = int(v["bottom"])
        j = int(v["line"])
        t = strip(j, L, 19)
        for dl, du, dx in itertools.product([-2, -1, 0, 1, 2], [-2, -1, 0, 1, 2], [-2, 0, 2]):
            s = t[a + dl : b + du, 3 + dx : 35 + dx]
            F.append(mass(s)[0])
            meta.append((v["addr"], dl, du, dx))
    S = transform(F) @ Y.T
    rows = []
    for i, r in enumerate(S):
        pp = np.argsort(-r)[:5]
        p = Z[pp[0]]
        m = meta[i]
        rows.append(
            dict(
                addr=m[0],
                da=m[1],
                db=m[2],
                dx=m[3],
                match=p["addr"],
                old=p["old"],
                score=round(float(r[pp[0]]), 6),
                ids=" ".join(Z[k]["old"] for k in pp),
            )
        )
    table("zrob.tsv", rows)
    for v in W:
        a = [q for q in rows if q["addr"] == v["addr"]]
        print(v["addr"], Counter(q["old"] for q in a), Counter(q["match"] for q in a).most_common(6))


def feet():
    W = olddata("zchosen.tsv")
    I = picture("Z35")
    L = light(I)
    R = []
    for t in W:
        if t["old"] not in ["2094", "806", "1472"] and t["addr"] != "20.0+":
            continue
        a, b = int(t["top"]), int(t["bottom"])
        base = strip(int(t["line"]), L)

        def val(s, h=0.75):
            u = s.sum(0)
            m = int(round(np.arange(len(u)) @ u / max(1, u.sum())))
            v = s[int(len(s) * h) :]
            return float(v[:, :m].sum() / max(0.001, v.sum()))

        v = base[a:b, 3:-3]
        J = {}
        for k in range(5):
            h = 0.65 + k * 0.05
            J["p%d" % round(h * 100)] = round(val(v, h), 5)
        z = [
            val(base[a + x : b + y, 3 + dx : 29 + dx])
            for x, y, dx in itertools.product(range(-2, 3), range(-2, 3), (-2, 0, 2))
        ]
        R.append(
            dict(
                addr=t["addr"],
                old=t["old"],
                **J,
                min=round(min(z), 5),
                max=round(max(z), 5),
                lt15=sum(v < 0.15 for v in z),
                trials=len(z),
            )
        )
    table("zfeet.tsv", R)
    for c in ["2094", "806", "1472", "0"]:
        h = [t for t in R if t["old"] == c]
        print(
            c,
            len(h),
            min(v["p75"] for v in h),
            max(v["p75"] for v in h),
            min(v["min"] for v in h),
            max(v["max"] for v in h),
            sum(v["lt15"] for v in h),
        )


def feat(g):
    def unit(x):
        z = np.ravel(x)
        return z / np.maximum(np.linalg.norm(z), 0.001)

    d0 = cv2.distanceTransform(np.uint8(g < 0.4), cv2.DIST_L2, 5)
    q = np.exp(-d0 / 3.1)
    # orientation over 8 overlapping gradient bins, signed
    b = cv2.GaussianBlur(g, (9, 9), 1.45)
    gx = cv2.Sobel(b, cv2.CV_32F, 1, 0)
    gy = cv2.Sobel(b, cv2.CV_32F, 0, 1)
    r = cv2.magnitude(gx, gy)
    # use soft voting
    shape = 9
    o = []
    for theta in np.arange(8) * np.pi / 4:
        dot = gx * float(np.cos(theta)) + gy * float(np.sin(theta))
        ai = np.maximum(dot - 0.64 * r, 0)
        a = cv2.GaussianBlur(ai, (15, 15), 3.3)
        o.append(cv2.resize(a, (shape, shape), interpolation=cv2.INTER_LINEAR))
    hist = np.stack(o)
    hist /= np.sqrt((hist * hist).sum(0, keepdims=True) + 0.025)
    c = cv2.resize(cv2.GaussianBlur(q, (11, 11), 1.5), (16, 16), interpolation=cv2.INTER_AREA)
    d = cv2.resize(b, (16, 16), interpolation=cv2.INTER_AREA)
    return unit(
        np.concatenate([unit(hist) * 0.80, unit(c - c.mean()) * 0.46, unit(d - d.mean()) * 0.4])
    )


def checkforms():
    T = querytiles()
    S = standard()
    M = np.float32([feat(t) for t in T.values()]) @ np.float32([feat(a) for a in S]).T
    E = {q["symbol"]: q for q in get("zglyph.tsv")}
    for n, s in enumerate(T):
        d = M[n, :2218]
        ix = np.argsort(-d)
        g = d[ix[0]] - d[ix[1]]
        grade = "E" if d.max() >= 0.98 and g >= 0.025 else "I" if s.startswith("img") else "S"
        assert str(ix[0] + 1) == E[s]["old"] and grade == E[s]["grade"], s
    print("Printed glyphs to reference set", len(T), Counter(e["grade"] for e in E.values()))


def checkalign():
    T = querytiles()
    I = picture("Z35")
    Z = ref()
    for gen, func, tag in [(1, prep, "fit"), (2, prep2, "alt")]:
        checks = []
        ranks = []
        for j, z in Z.items():
            p = func(j, I, z, T)
            np.savez(U / f"{tag}{j:02}.npz", *p)
            D, K = skip(p)
            for i, q in enumerate(D):
                k = K[i]
                l, r, a, b, x, y = p[2][k]
                ranks.append(dict(line=j, after=i, top=a, bottom=b, gain=round(float(q), 4)))
            for i, sym in enumerate(z):
                d, _ = skip(p, 5.9, i)
                checks.append(
                    dict(line=j, pos=i + 1, chosen=int(d.argmax()), rank=int((d > d[i]).sum()) + 1)
                )
        k = "" if gen == 1 else "2"
        ranks.sort(key=lambda q: -q["gain"])
        table("zgaps" + k + ".tsv", ranks)
        table("zskiptest" + k + ".tsv", checks)
        assert [w["chosen"] for w in checks] == [
            int(w["chosen"]) for w in get("zskiptest" + k + ".tsv")
        ]
        assert [(w["line"], w["after"]) for w in ranks[:25]] == [
            (int(w["line"]), int(w["after"])) for w in get("zgaps" + k + ".tsv")[:25]
        ]
        print(gen, "gaps", len(ranks), "control top-1", sum(w["rank"] == 1 for w in checks), flush=True)
    w = stream()
    for v, r in zip(w, get("zchosen.tsv")):
        assert (
            v["addr"] == r["addr"]
            and v["top"] == int(r["top"])
            and v["bottom"] == int(r["bottom"])
            and str(v["stable"]) == r["stable"]
        ), v
    assert len(w) == len(get("zchosen.tsv"))
    print("All selected cut intervals matched")


def compare():
    for name, cols in [
        ("zrob", "addr match old"),
        ("zjack", "addr near agree"),
        ("zfeet", "addr lt15"),
        ("zdrop", "addr src no target"),
    ]:
        orig = get(name + ".tsv")
        new = olddata(name + ".tsv")
        assert len(orig) == len(new)
        failed = [
            i for i, (a, b) in enumerate(zip(orig, new)) if any(a[k] != b[k] for k in cols.split())
        ]
        assert not failed, (name, failed[:8])
    print("All comparisons passed")


if __name__ == "__main__":
    checkforms()
    checkalign()
    atlas()
    stats(olddata("zchosen.tsv"))
    robust()
    feet()
    compare()
