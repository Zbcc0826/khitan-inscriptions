"""Typeset the fortune comparison from measured loci. No facsimile or font file is embedded.
Usage: python tools/figure_fortune.py /path/to/NotoSerifKhitanSmallScript-Regular.ttf
"""

import csv
import hashlib
import sys
from html import escape
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]


def rows(name):
    with (ROOT / "data" / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def make(font):
    first = {r["id"]: r["signs"] for r in rows("studies/fortune/boxes.tsv")}
    second = {r["id"]: r["signs"] for r in rows("studies/season/boxes.tsv")}
    code = {r["CWJ"]: ord(r["sign"]) for r in rows("corpus/codepoints.tsv")}
    out = [
        """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1060 414" width="1060" height="414" role="img" aria-labelledby="title desc">
    <title id="title">祸福和四时之后的九个原字</title>
    <desc id="desc">两组各有第三个原字不同。副部署是 254 和 349，详稳是 349 和 107。按字体排写，未改字。</desc>
    <rect width="1060" height="414" fill="#faf8f1"/>
    <g font-family="PingFang SC,Noto Sans CJK SC,Microsoft YaHei,sans-serif" fill="#183938">"""
    ]
    face = TTFont(font)
    cmap = face.getBestCmap()
    glyphs = face.getGlyphSet()

    def text(x, y, s, size=20, mid=True, color="#415957", weight=400):
        anchor = "middle" if mid else "start"
        out.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{color}" font-size="{size}" font-weight="{weight}">{escape(s)}</text>'
        )

    def sign(num, cx, cy, size, col):
        key = cmap[code[num]]
        glyph = face["glyf"][key]
        x = (glyph.xMax + glyph.xMin) / 2
        y = (glyph.yMax + glyph.yMin) / 2
        scale = size / max(glyph.xMax - glyph.xMin, glyph.yMax - glyph.yMin)
        pen = SVGPathPen(glyphs)
        glyphs[key].draw(pen)
        out.append(
            f'<path fill="{col}" transform="translate({cx} {cy}) scale({scale:.6f} {-scale:.6f}) translate({-x} {-y})" d="{pen.getCommands()}"/>'
        )

    labels = [
        ("耶律副部署", "UMR   32", [first[k] for k in "ABCD"]),
        ("耶律详稳", "Xiang   34.15–18", [second[k] for k in ("X15", "X16", "X17", "X18")]),
    ]
    red = "#9c371d"
    dark = "#183938"
    xs = [279, 431, 668, 927]
    text(26, 40, "行位", 21, False)
    for x, label in zip(xs, ("祸  /  四", "福  /  时", "常 ？", "无 ？"), strict=True):
        text(x, 40, label, 21, True, dark, 600)
    for j, (name, pos, words) in enumerate(labels):
        y = 57 + j * 158
        out.append(f'<path d="M24 {y}H1036" stroke="#adc4ba" stroke-width="1.4"/>')
        text(26, y + 67, name, 26, False, dark, 600)
        text(26, y + 103, pos, 18, False)
        seq = words
        for b, (x, w) in enumerate(zip(xs, seq, strict=True)):
            ids = w.split("-")
            n = len(ids)
            for i, v in enumerate(ids):
                diff = b >= 2 and i == 2
                cx = x if (n % 2 and i + 1 == n) else x - 18 + 36 * (i % 2)
                cy = y + 63 + (2 * (i // 2) - (n - 1) // 2) * 17
                if diff:
                    out.append(
                        f'<rect x="{cx - 17}" y="{cy - 17}" width="34" height="34" rx="5" fill="#f4ddca"/>'
                    )
                sign(v, cx, cy, 54 if n == 1 else 31, red if diff else dark)
                lx = x + (i - (n - 1) / 2) * 46
                text(lx, y + 141, v, 19, True, red if diff else dark, 650 if diff else 400)
                if i < n - 1:
                    text(lx + 23, y + 140, "·", 16)
    text(26, 398, "红字标出差异。各块从左至右，依原字号排写。", 17, False)
    out.append("</g></svg>")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    font = Path(sys.argv[1])
    if (
        hashlib.sha256(font.read_bytes()).hexdigest()
        != "3e164843a3f04b9f89b533a8cb87141b0ee72661b035a4229cb6f58934d44eba"
    ):
        raise ValueError("Font version differs from the measured Noto specimen")
    (ROOT / "docs" / "fortune.svg").write_text(make(font), encoding="utf8")
