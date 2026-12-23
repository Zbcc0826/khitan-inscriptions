"""Shared address space for public annotations and private facsimiles."""
from pathlib import Path
import csv, hashlib
root = Path(__file__).resolve().parents[1]
def read(path):
    with (root/path).open(encoding="utf8") as f:
        return list(csv.DictReader(f, delimiter="\t"))

def corpus():
    rows = read("local/layers/extended.tsv")
    assert len(rows)==21234
    for r in read("data/apparatus/zhun/zfinal.tsv"):
        rows.append(dict(doc="Z",work="Z",line=r["line"],slot=r["place"],num=r["symbol"],
                         token=r["symbol"],edition=r["line"],ok="1",status="原印"))
    assert len(rows)==22664
    return rows

def digest(rows):
    return hashlib.sha256("".join(
        f"{r['doc']}:{r['line']}:{r['slot']}:{r['num']}:{r['token']}\n" for r in rows
    ).encode()).hexdigest()
