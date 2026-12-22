"""Typeset the matters comparison from measured loci. No facsimile or font file is embedded.
Usage: python tools/figure_affairs.py /path/to/NotoSerifKhitanSmallScript-Regular.ttf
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
    samples = {t["test"]: t for t in rows("studies/affairs/bridge.tsv")}
    spaces = {
        (t["at"], t["n"]): t["series"].split()
        for t in rows("studies/affairs/boundaries.tsv")
        if t["method"] == "net"
    }
    code = {r["CWJ"]: ord(r["sign"]) for r in rows("corpus/codepoints.tsv")}
    out = [
        """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 418" width="1080" height="418" role="img" aria-labelledby="title desc">
    <title id="title">契丹大字的「诸事」在哪里结束？</title>
    <desc id="desc">第十九行前三字内部各空六像素，下一间隔为十一。第三十行前三字后只空四像素，第四字后空八像素。右侧为对应的小字假说，额外的原字是三四一。</desc>
    <rect width="1080" height="418" fill="#faf8f1"/>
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

    red, dark, green = "#9f3d22", "#173837", "#16675f"
    text(27, 42, "《耶律凖》", 21, False, dark, 600)
    text(440, 42, "大字印本代号及拓片字间净空", 21, True, dark, 600)
    text(884, 42, "小字对读假说", 21, True, dark, 600)
    for i, (tag, label) in enumerate([("affairs3", "第 19 行"), ("affairs4", "第 30 行")]):
        d = samples[tag]
        a = d["large"].split()
        b = d["small"].split("-")
        n = len(a)
        assert n == len(b)
        start = d["at"].split("–")[0]
        gaps = spaces[start, str(n)]
        y = 60 + 154 * i
        out.append(f'<path d="M24 {y}H1056" stroke="#adc4ba" stroke-width="1.5"/>')
        text(30, y + 62, label, 24, False, dark, 600)
        text(30, y + 100, d["at"], 17, False)
        for j, gap in enumerate(gaps):
            x = 203 + j * 117
            inside = j > 0 and j < n
            col = green if inside else red
            height = 3.2 * int(gap)
            out.append(
                f'<rect x="{x - 7}" y="{y + 96 - height:.2f}" width="14" height="{height:.2f}" fill="{col}" rx="1.8"/>'
            )
            text(x, y + 122, gap, 20, True, col, 600)
            if j == n:
                break
            text(x + 58.5, y + 50, a[j], 21, True, red if j == 3 else dark, 600)
            text(x + 58.5, y + 87, b[j], 21, True, red if j == 3 else green)
        for j, num in enumerate(b):
            cx = 884 if n == 3 and j == 2 else 861 + 46 * (j % 2)
            cy = y + 36 + 46 * (j // 2)
            if j == 3:
                out.append(
                    f'<rect x="{cx - 22}" y="{cy - 22}" width="44" height="44" fill="#f5ddc8" rx="6"/>'
                )
            sign(num, cx, cy, 39, red if j == 3 else dark)
        text(884, y + 134, "ui-s-d" if n == 3 else "ui-s-d-er ？", 21, True, red if i else dark, 600)
    text(
        28,
        399,
        "竖条为净空像素数。红条是拟定的组外间隔，绿条在组内。数字为小字原字号。右图按字表排写。",
        17,
        False,
    )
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
    (ROOT / "docs" / "affairs.svg").write_text(make(font), encoding="utf8")
