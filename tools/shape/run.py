"""Run the open Khitan shape experiment. Everything is written to local/ only."""

import os
import subprocess
import sys
from argparse import ArgumentParser
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent
ROOT = SCRIPT.parents[1]
sys.path.insert(0, str(ROOT))
from khitan.core import DATA, LOCAL, read, require
from khitan.sources import check_group

BASE = LOCAL / "shape"
OUT = BASE / "work"
TABLES = DATA / "studies" / "shape"
STEPS = {
    "train": [
        ("grid", "hanrect"),
        ("train", "hantrain", "prepare", "train"),
        ("vis", "hanbench", "prep"),
        ("score", "hanscore"),
        ("adapt", "hanadapt"),
    ],
    "rank": [
        ("large", "hanlarge", "prep"),
        ("anchors", "hanhold"),
        ("single", "hsingle"),
        ("map", "hmap"),
        ("loan", "hloan"),
        ("filter", "hgate"),
    ],
    "phrases": [
        ("phrase", "hphrase"),
        ("month", "hcontrol"),
        ("term", "htrans"),
        ("change", "hablate"),
    ],
    "learn": [("learn", "hlearn")],
}


def compare():
    total = 0
    errors = []
    for source in sorted(TABLES.glob("*.tsv")):
        if source.name in {"inputs.tsv", "labels.tsv"}:
            continue
        expected = read(source)
        path = OUT / source.name
        if not path.exists():
            errors.append((source.name, "missing"))
            continue
        actual = read(path)
        n = sum(a != b for a, b in zip(expected, actual)) + abs(len(expected) - len(actual))
        total += len(expected)
        if n:
            errors.append((source.name, n))
    print("rows checked", total, "differences", errors)
    if errors:
        raise SystemExit(
            "Review local numerical and edition differences. Do not overwrite the reference tables."
        )


def run(stage):
    BASE.mkdir(parents=True, exist_ok=True)
    if stage == "compare":
        return compare()
    check_group("shape")
    if stage in ("rank", "phrases"):
        from khitan.database import load_layer

        require(
            len(list(load_layer("extended"))) == 21234, "Rebuild the extended small-script layer first"
        )
        require((LOCAL / "zhun" / "witness.png").is_file(), "Run tools/zhun_extract.py first")
    if stage == "check":
        print("All shape inputs match")
        return
    env = os.environ.copy()
    env.update(OMP_NUM_THREADS="3", OPENBLAS_NUM_THREADS="1")
    for title, program, *args in STEPS[stage]:
        log = BASE / (title + ".log")
        print(title, "->", log.relative_to(ROOT), flush=True)
        with log.open("w", encoding="utf-8") as f:
            subprocess.run(
                [sys.executable, "-u", str(SCRIPT / (program + ".py")), *args],
                cwd=ROOT,
                env=env,
                stdout=f,
                stderr=subprocess.STDOUT,
                check=True,
            )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["check", *STEPS, "compare", "all"])
    stage = parser.parse_args().stage
    for part in [*STEPS, "compare"] if stage == "all" else [stage]:
        run(part)
