"""Validate additions in separate, non-destructive local datasets."""

import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from .core import (
    CAT,
    CORPUS,
    LARGE_ID,
    LOCAL,
    from_num,
    index,
    legible,
    number,
    read,
    require,
    signs,
)

IDENT = re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,63}")
HEADERS = (
    "id",
    "script",
    "title",
    "edition",
    "source",
    "locator",
    "rights",
    "contributor",
    "group",
    "scope",
)
LINE_FIELDS = {"line", "blocks", "locator"}
REQUIRED = {"line", "blocks"}
EXTRA_FIELDS = {"item", "url", "notes", "tooling", "lines"}
CUSTOM = LOCAL / "additions"


def text(s, label):
    require(
        isinstance(s, str) and s.strip() == s and 0 < len(s) <= 2000,
        f"expected nonempty text in {label}",
    )
    require(not any(ord(c) < 32 for c in s), f"control character in {label}")
    return s


def pairs(items):
    result = {}
    for k, v in items:
        require(k not in result, f"duplicate JSON key: {k}")
        result[k] = v
    return result


def parse_block(script, block):
    text(block, "block")
    if script == "small":
        token = block if all(ch in signs() for ch in block) else from_num(block)
        return number(token), token, int(legible(token))
    require(LARGE_ID.fullmatch(block), f"invalid large-script ID {block}")
    if block.startswith("U+"):
        n = int(block[2:], 16)
        require(n <= 0x10FFFF and not 0xD800 <= n <= 0xDFFF, "invalid scalar")
    if block.startswith("P"):
        p = int(block[1:], 16)
        require(
            0xE000 <= p <= 0xF8FF or 0xF0000 <= p <= 0xFFFFD or 0x100000 <= p <= 0x10FFFD,
            "P prefix is for private-use code points",
        )
    return block, "", int(block not in ("□", "※"))


def parse(path):
    obj = json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=pairs)
    require(isinstance(obj, dict), "one object per JSON file")
    extra = set(obj) - set(HEADERS) - EXTRA_FIELDS
    require(not extra, f"unknown field(s): {sorted(extra)}")
    for name in HEADERS:
        text(obj.get(name), name)
    for key in EXTRA_FIELDS - {"lines"}:
        if key in obj:
            text(obj[key], key)
    require(IDENT.fullmatch(obj["id"]) and ".." not in obj["id"], "unsafe id")
    require(re.fullmatch(r"[A-Za-z0-9_.+-]{1,80}", obj["group"]), "invalid group")
    script = obj["script"]
    require(script in ("small", "large"), "script must be small or large")
    require(obj["scope"] in {"example", "excerpt", "full"}, "scope must be example, excerpt or full")
    if "item" in obj:
        item = index(read(CAT / "items.tsv"), "id").get(obj["item"])
        require(item, "unknown catalog item; omit item for a new object")
        right = {"小字": "small", "大字": "large"}.get(item["script"])
        require(right is None or right == script, "catalog script differs")
        groups = {d["holdout"] for d in read(CORPUS / "documents.tsv") if d["key"] == obj["item"]}
        if obj["item"] == "lm21":
            groups.add("Zhun")
        require(not groups or obj["group"] in groups, f"reuse existing group {sorted(groups)}")
    if "url" in obj:
        u = urlsplit(obj["url"])
        require(
            u.scheme in ("http", "https") and u.hostname and not u.username and not u.password,
            "invalid public URL",
        )
    require(isinstance(obj.get("lines"), list) and obj["lines"], "empty lines")
    cells, last = [], 0
    for line in obj["lines"]:
        require(
            isinstance(line, dict) and REQUIRED <= set(line) <= LINE_FIELDS,
            "each line needs line, blocks and optionally locator",
        )
        j, blocks = line["line"], line["blocks"]
        require(type(j) is int and last < j < 2**31, "line numbers must be positive and increasing")
        require(isinstance(blocks, list) and blocks, "empty line")
        loc = text(line.get("locator", obj["locator"]), "locator")
        for k, block in enumerate(blocks, 1):
            code, token, ok = parse_block(script, block)
            cells.append(
                {
                    "doc": obj["id"],
                    "script": script,
                    "line": j,
                    "slot": k,
                    "work": obj["group"],
                    "edition": j,
                    "num": code,
                    "token": token,
                    "ok": str(ok),
                    "origin": obj["source"],
                    "status": obj["scope"],
                    "locator": loc,
                }
            )
        last = j
    return obj, cells


def additions(folder=CUSTOM):
    reserved = {d["doc"].casefold() for d in read(CORPUS / "documents.tsv")} | {"zhun"}
    for path in sorted(Path(folder).glob("*.json")):
        obj, rows = parse(path)
        key = obj["id"].casefold()
        require(key not in reserved, f"conflicting document ID: {key}")
        reserved.add(key)
        yield obj, rows


def install(path, folder=CUSTOM, check_only=False):
    original, rows = parse(path)
    folder = Path(folder)
    key = original["id"]
    # Validate the candidate and reject collisions before opening an output file.
    occupied = {d["doc"].casefold() for d in read(CORPUS / "documents.tsv")} | {"zhun"}
    occupied.update(o["id"].casefold() for o, _ in additions(folder))
    require(key.casefold() not in occupied, f"choose a distinct id, already in use: {key}")
    dest = folder / (key + ".json")
    require(not dest.exists(), "refusing to overwrite local data")
    if not check_only:
        folder.mkdir(exist_ok=True, parents=True)
        payload = json.dumps(original, ensure_ascii=False, indent=2) + "\n"
        with dest.open("x", encoding="utf-8") as stream:
            stream.write(payload)
    return {
        "id": key,
        "scope": original["scope"],
        "script": original["script"],
        "positions": len(rows),
        "saved": not check_only,
    }
