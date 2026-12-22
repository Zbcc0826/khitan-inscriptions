"""Typeset the 119 comparison from measured loci. No facsimile or font file is embedded.
Usage: python tools/figure_119.py /path/to/NotoSerifKhitanSmallScript-Regular.ttf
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
    data = rows("studies/119/head262.tsv")
    code = {r["CWJ"]: ord(r["sign"]) for r in rows("corpus/codepoints.tsv")}
    labels = {"Dao": "道宗哀册", "Ren": "仁懿哀册", "Zhong": "萧仲恭志"}
    colors = ("#152f31", "#185954", "#9d391f", "#364e4f")
    out = [
        """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1020 420" width="1020" height="420" role="img" aria-labelledby="title desc">
    <title id="title">单块 119 与相邻字组</title>
    <desc id="desc">两篇哀册为 280、262、119。萧仲恭志为 026、262、119。第四块各异。字形按 Noto 排写，非摹拓。</desc>
    <rect width="1020" height="420" fill="#f8f7f0"/>
    <rect x="598" y="12" width="138" height="384" rx="8" fill="#f1e1d5"/>
    <g font-family="PingFang SC,Noto Sans CJK SC,Microsoft YaHei,sans-serif" fill="#193639">"""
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

    text(42, 45, "碑  名   /   起始行位", 20, False)
    xs = (337, 499, 667, 876)
    for x, word, col in zip(xs, ["何 / 一", "事", "待释", "下一块"], colors):
        text(x, 45, word, 21, True, col, 600)
    core = [r for r in data if r["ABC"].split()[-1] == "119"]
    assert [r["at"].split()[0] for r in core] == list(labels)
    for i, r in enumerate(core):
        name, coord = r["at"].split()
        y = 62 + 114 * i
        out.append(f'<path d="M34 {y}H988" stroke="#b3c2bc" stroke-width="1.3"/>')
        text(42, y + 47, labels[name], 26, False, colors[0], 600)
        text(42, y + 81, name + "  " + coord, 19, False)
        seq = r["ABC"].split() + [r["after"].split()[0]]
        for x, block, col in zip(xs, seq, colors):
            parts = block.split("-")
            if len(parts) == 1:
                sign(parts[0], x, y + 43, 52, col)
            else:
                assert len(parts) == 4
                for k, z in enumerate(parts):
                    sign(z, x + (-16 if k % 2 == 0 else 16), y + 43 + (-15 if k < 2 else 15), 28, col)
            text(x, y + 99, block, 19, True, col, 500)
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
    (ROOT / "docs" / "119.svg").write_text(make(font), encoding="utf8")
