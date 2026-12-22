"""Regenerate the public inputs inventory after reviewing an intended edition change."""

import hashlib
from argparse import ArgumentParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def snapshot():
    sources = [ROOT / "LICENSE"]
    for d in ["licenses", "data", "examples"]:
        sources.extend(p for p in (ROOT / d).rglob("*") if not p.name.startswith(".") and p.is_file())
    result = []
    for path in sorted(sources):
        if path.is_symlink() or path.suffix not in {"", ".json", ".md", ".txt", ".tsv"}:
            raise ValueError(f"review file type: {path}")
        source = path.read_bytes()
        source.decode("utf8")
        if b"\r" in source:
            raise ValueError(f"please use LF in {path}")
        digest = hashlib.sha256(source).hexdigest()
        result.append(f"{digest}  {path.relative_to(ROOT).as_posix()}\n")
    return "".join(result)


if __name__ == "__main__":
    cmd = ArgumentParser(description=__doc__)
    cmd.add_argument("--write", action="store_true", help="only after reviewing intended changes")
    args = cmd.parse_args()
    path = ROOT / "SHA256SUMS"
    result = snapshot()
    if args.write:
        path.write_bytes(result.encode("utf-8"))
    elif not path.is_file() or path.read_bytes() != result.encode("utf8"):
        raise SystemExit("Release data differ. Review the diff before updating the manifest.")
    print("Checked", len(result.splitlines()), "public input files")
