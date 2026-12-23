"""Typeset Batches 26-36 disambiguation and reign-anchor glyph comparisons.
No facsimile or font file is embedded; outputs pure vector paths from Noto.
Usage: python3 tools/figure_disambig.py /path/to/NotoSerifKhitanSmallScript-Regular.ttf
"""

import csv
import hashlib
import sys
from html import escape
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]


def load_codepoints():
    with (ROOT / "data/corpus/codepoints.tsv").open(encoding="utf-8-sig", newline="") as f:
        return {r["CWJ"]: ord(r["sign"]) for r in csv.DictReader(f, delimiter="\t")}


def make(font_path):
    code = load_codepoints()
    face = TTFont(font_path)
    cmap = face.getBestCmap()
    glyphs = face.getGlyphSet()

    bg = "#f8f7f0"
    hi_bg = "#f1e1d5"
    ink = "#152f31"
    teal = "#185954"
    red = "#9d391f"
    muted = "#415957"
    slate = "#364e4f"
    rule = "#b3c2bc"

    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1060 540" width="1060" height="540" role="img" aria-labelledby="title desc">',
        '    <title id="title">第 26 至 36 批关键消歧与纪年原字对照</title>',
        '    <desc id="desc">韩高十志跨行招討、迪烈王与胡睹堇 178-345 同形消歧、白塔乙大定纪年三源互证、宣懿哀册大康元年双块锁定。字形按 Noto 排写，非摹拓。</desc>',
        f'    <rect width="1060" height="540" fill="{bg}"/>',
        f'    <g font-family="PingFang SC,Noto Sans CJK SC,Microsoft YaHei,sans-serif" fill="{ink}">',
    ]

    def text(x, y, s, size=19, mid=True, color=muted, weight=400):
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

    def draw_block(block, cx, cy, col):
        parts = block.split("-")
        n = len(parts)
        if n == 1:
            sign(parts[0], cx, cy, 50, col)
        elif n == 2:
            sign(parts[0], cx - 17, cy, 32, col)
            sign(parts[1], cx + 17, cy, 32, col)
        elif n == 3:
            sign(parts[0], cx - 16, cy - 14, 28, col)
            sign(parts[1], cx + 16, cy - 14, 28, col)
            sign(parts[2], cx, cy + 16, 28, col)
        elif n == 4:
            for k, z in enumerate(parts):
                sign(z, cx + (-16 if k % 2 == 0 else 16), cy + (-15 if k < 2 else 15), 28, col)
        else:
            raise ValueError(f"Unsupported block length {n}: {block}")

    xs = (375, 550, 735, 925)
    text(38, 44, "篇名 / 坐标", 20, False, muted, 500)
    text(xs[0], 44, "前项", 20, True, ink, 600)
    text(xs[1], 44, "对照项一", 20, True, teal, 600)
    text(xs[2], 44, "对照项二", 20, True, red, 600)
    text(xs[3], 44, "后项", 20, True, slate, 600)

    # Four corpus-verified breakthrough rows
    rows = [
        (
            "韩高十志 · 跨行招討",
            "Gao 23.30–24.2",
            [
                ("040", "西", ink, False),
                ("015", "招（旧误百）", teal, False),
                ("029", "跨行討（旧误五）", red, True),
                ("368", "四", slate, False),
            ],
        ),
        (
            "迪烈 / 胡睹堇 · 同形消歧",
            "Nan 24.7–8 / Hu 10.23–24",
            [
                ("264-289", "獄（Nan 24.7）", ink, False),
                ("178-345", "空（Nan 24.8）", red, True),
                ("178-345", "孔（Hu 10.23）", red, True),
                ("207-011", "孟之（Hu 10.24）", slate, False),
            ],
        ),
        (
            "白塔题记乙 · 1173 铁证",
            "B 1.1–4",
            [
                ("243", "天", ink, False),
                ("218-051-184", "大定（三源互证）", red, True),
                ("240", "十", teal, False),
                ("166", "三", slate, False),
            ],
        ),
        (
            "宣懿哀册 · 大康元年",
            "Xuan 5.1–4",
            [
                ("373", "大", ink, False),
                ("247-019-137", "康（双块锁定）", red, True),
                ("092-097", "元", teal, False),
                ("122", "年", slate, False),
            ],
        ),
    ]

    for i, (title, coord, cells) in enumerate(rows):
        y = 62 + 112 * i
        out.append(f'<path d="M30 {y}H1030" stroke="{rule}" stroke-width="1.3"/>')
        text(38, y + 46, title, 21, False, ink, 600)
        text(38, y + 78, coord, 16, False, muted, 400)
        for x, (block, gloss, col, is_hi) in zip(xs, cells):
            if is_hi:
                out.append(f'<rect x="{x - 74}" y="{y + 8}" width="148" height="96" rx="6" fill="{hi_bg}"/>')
            draw_block(block, x, y + 42, col)
            text(x, y + 83, block, 15, True, col, 500)
            text(x, y + 101, gloss, 13, True, col if is_hi else muted, 500 if is_hi else 400)

    out.append(f'<path d="M30 510H1030" stroke="{rule}" stroke-width="1.3"/>')
    text(38, 530, "字形按 Noto Serif Khitan Small Script 原字表排写，非摹拓。红底标出第 26–36 批关键消歧与原典锁定块。", 14, False, muted, 400)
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
    out_path = ROOT / "docs/disambig.svg"
    out_path.write_text(make(font), encoding="utf8")
    print(f"Wrote {out_path} ({out_path.stat().st_size} bytes)")
