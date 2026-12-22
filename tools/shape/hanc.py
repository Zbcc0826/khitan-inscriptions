"""Local inputs and output roots for the optional shape experiment."""

import functools
import os
from pathlib import Path

import cv2 as c

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "data" / "studies" / "shape"
D = ROOT / "local" / "shape" / "work"
R = ROOT / "local" / "sources"
V = D / "visual"
V.mkdir(exist_ok=True, parents=True)
N = {"D": "T1405-1", "X": "T1406-2"}


@functools.lru_cache(maxsize=4)
def page(n):
    f = R / (N[n] + ".jpg")
    return c.imread(os.fspath(f), c.IMREAD_GRAYSCALE)
