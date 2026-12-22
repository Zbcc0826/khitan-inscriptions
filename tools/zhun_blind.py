import csv
import hashlib
import random

from zhun_vision import (
    ROOT,
    Image,
    U,
    bounds,
    get,
    np,
    olddata,
    picture,
    querytiles,
    ref,
    strip,
    table,
)


def prepblind():
    I = picture("Z35")
    T = querytiles()
    Z = ref()
    f = U / "prefixes"
    f.mkdir(parents=True, exist_ok=True)
    # artificial omissions in first position to verify that the test has sensitivity.
    rng = random.Random(926512)
    c = [(j, 0) for j in range(1, 37)] + [(j, 1) for j in (3, 7, 11, 20, 26, 33)]
    rng.shuffle(c)
    R = []
    for i, (j, drop) in enumerate(c, 1):
        a, b = bounds(j)
        m = strip(j, I)
        first = Z[j][drop : drop + 6]
        p = Image.fromarray(m[a : a + 306])
        q = Image.fromarray(np.uint8(np.vstack([T[z["symbol"]] for z in first]) * 255))
        p.save(f / f"R{i:02}.pgm")
        q.save(f / f"F{i:02}.pgm")
        R.append(dict(pair=i, line=j, drop=drop, top=a, ct=" ".join(t["symbol"] for t in first)))
    table("prefix_key.tsv", R)


if __name__ == "__main__":
    prepblind()
    assert olddata("prefix_key.tsv") == get("prefix_key.tsv")
    with (ROOT / "data" / "apparatus" / "zhun" / "prefix_hash.tsv").open() as f:
        g = list(csv.DictReader(f, delimiter="\t"))
    for r in g:
        assert hashlib.sha256((U / "prefixes" / r["file"]).read_bytes()).hexdigest() == r["sha256"]
    print("Blind inputs reproduced", len(g))
