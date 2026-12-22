"""Compare two long blocks across texts and list all controls for sign alternations."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from khitan.database import load_layer
from khitan.season import run

if __name__ == "__main__":
    print(run(load_layer("extended")))
