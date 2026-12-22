"""Shared file formats. All identifiers are strings; a leading zero matters."""

import csv
import hashlib
import os
import re
import tempfile
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
LOCAL = ROOT / "local"
CAT = DATA / "catalog"
CORPUS = DATA / "corpus"
APP = DATA / "apparatus"
DB = LOCAL / "research.sqlite"
SOURCES = LOCAL / "sources"
LARGE_ID = re.compile(r"(?:[AB][1-9][0-9]*|P[0-9A-F]{4,6}|U\+[0-9A-F]{4,6}|□|※)")
FIELDS = (
    "doc",
    "line",
    "slot",
    "work",
    "edition",
    "num",
    "token",
    "ok",
    "origin",
    "status",
    "wtab",
    "itab",
    "box",
)


def require(condition, reason):
    if not condition:
        raise ValueError(str(reason))


def read(path):
    with Path(path).open(newline="", encoding="utf-8-sig") as stream:
        records = csv.DictReader(stream, delimiter="\t", strict=True)
        cols = records.fieldnames or []
        require(cols and len(cols) == len(set(cols)) and "" not in cols, f"invalid TSV header: {path}")
        result = []
        for i, row in enumerate(records, 2):
            require(None not in row and None not in row.values(), f"invalid TSV: {path}:{i}")
            result.append(row)
        return result


@contextmanager
def atomic(path):
    """A failed write never truncates an existing file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, new = tempfile.mkstemp(dir=path.parent, prefix=".tmp-", suffix=path.suffix)
    os.close(fd)
    try:
        yield Path(new)
        os.replace(new, path)
    finally:
        Path(new).unlink(missing_ok=True)


def write(path, rows, fields=None):
    fields = fields or tuple(rows[0])
    with atomic(path) as dest, dest.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, delimiter="\t", fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 18), b""):
            digest.update(chunk)
    return digest.hexdigest()


def index(rows, field):
    result = {}
    for r in rows:
        value = r[field]
        require(value and value not in result, f"missing or duplicate {field}={value!r}")
        result[value] = r
    return result


@lru_cache(maxsize=1)
def signs():
    rows = read(CORPUS / "codepoints.tsv")
    index(rows, "CWJ")
    index(rows, "sign")
    d = {r["sign"]: r["CWJ"] for r in rows}
    d.update({"□": "□", "※": "※"})
    return d


@lru_cache(maxsize=1)
def glyphs():
    result = {n: ch for ch, n in signs().items()}
    result["215"] = result["x460"]  # Chinggeltei 1985 / mapping fallback
    return result


def from_num(text):
    try:
        return "".join(glyphs()[n] for n in text.split("-"))
    except KeyError as e:
        raise ValueError(f"unknown small-script sign {e.args[0]!r} in {text!r}") from None


def number(token):
    try:
        return "-".join(signs()[ch] for ch in token)
    except KeyError as e:
        raise ValueError(f"unmapped character U+{ord(e.args[0]):04X}") from None


def legible(token):
    return bool(token) and "□" not in token and "※" not in token


def position(row):
    return row["doc"], int(row["line"]), int(row["slot"])


def metrics(rows):
    digest = hashlib.sha256()
    seen, symbols, complete = set(), 0, 0
    for row in rows:
        digest.update(
            ("\t".join(str(row[k]) for k in ("doc", "line", "slot", "token")) + "\n").encode("utf-8")
        )
        if legible(row["token"]):
            complete += 1
            symbols += len(row["token"])
            seen.add(row["token"])
    return dict(
        slots=len(rows), complete=complete, distinct=len(seen), signs=symbols, digest=digest.hexdigest()
    )
