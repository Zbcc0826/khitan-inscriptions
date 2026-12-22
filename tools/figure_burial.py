"""python tools/figure_burial.py /path/to/NotoSerifKhitanSmallScript-Regular.ttf [--nu | --gather]"""

import hashlib
import sys
from html import escape
from pathlib import Path

from figure_119 import ROOT, rows
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

OBS = [
    ("故耶律氏铭石", "第 16 行", "150-235-169-154", "宰相之", "掩  闭"),
    ("镇国上将军", "第 24 行", "082.1-172-236", "诸翁", "掩  闭"),
    ("耶律永宁郎君", "第 32 行", "180-140", "（父太）师之", "后见“时”"),
]


def make(font, nu=False, gather=False):
    codes = {r["CWJ"]: ord(r["sign"]) for r in rows("corpus/codepoints.tsv")}
    face = TTFont(font)
    cmap = face.getBestCmap()
    glyphs = face.getGlyphSet()
    dark = "#163637"
    teal = "#0e6259"
    red = "#8d3e26"
    out = [
        """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1060 500" width="1060" height="500" role="img" aria-labelledby="t d">
<title id="t">两处完整的 B P 和永宁一处存疑写法</title>
<desc id="d">按原字号重排。前两处右接掩闭，永宁右上原字存疑，最后一字亦待核。</desc>
<rect width="1060" height="500" fill="#faf8f1"/>
<rect x="403" y="16" width="172" height="425" rx="6" fill="#e1eee8"/>
<rect x="586" y="16" width="207" height="425" rx="6" fill="#f4e5d8"/>
<g font-family="PingFang SC, Noto Sans CJK SC, Microsoft YaHei, sans-serif">"""
    ]

    def text(x, y, s, sz=20, col=dark, align="middle", weight=400):
        out.append(
            f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{sz}" font-weight="{weight}" fill="{col}">{escape(s)}</text>'
        )

    def block(code, x, y, sz, col):
        nums = code.split("-")
        for i, n in enumerate(nums):
            cx = x + (
                0
                if len(nums) == 1 or (i == 2 and len(nums) == 3)
                else (-1 if i % 2 == 0 else 1) * sz * 0.60
            )
            cy = y + (0 if len(nums) < 3 else (-1 if i < 2 else 1) * sz * 0.57)
            if n == "?":
                out.append(
                    f'<rect x="{cx - 16}" y="{cy - 16}" width="32" height="32" rx="2" stroke="{col}" stroke-dasharray="4 3" stroke-width="1.6" fill="none"/>'
                )
                text(cx, cy + 9, "?", 25, col)
                continue
            key = cmap[codes[n]]
            g = face["glyf"][key]
            dx = (g.xMax + g.xMin) / 2
            dy = (g.yMax + g.yMin) / 2
            s = sz / max(g.xMax - g.xMin, g.yMax - g.yMin)
            pen = SVGPathPen(glyphs)
            glyphs[key].draw(pen)
            out.append(
                f'<path fill="{col}" transform="translate({cx} {cy}) scale({s:.6f} {-s:.6f}) translate({-dx} {-dy})" d="{pen.getCommands()}"/>'
            )

    if gather:
        from khitan.gather import D, F, K, Q, R, W

        out[:] = [
            """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 865" width="1080" height="865" role="img" aria-labelledby="t d">
<title id="t">亲属与相识之后的三种接续</title>
<desc id="d">在的前面，迪烈王和太山写 D，玦和仲恭写 Q，娘子不加字。韩敌烈和耶律贵在亲属后直接写 D W。对读只比较字序。</desc>
<rect width="1080" height="865" fill="#faf8f1"/>
<rect x="484" y="19" width="126" height="737" rx="6" fill="#f3e2cf"/>
<rect x="624" y="19" width="118" height="737" rx="6" fill="#dfede7"/>
<g font-family="PingFang SC, Noto Sans CJK SC, Microsoft YaHei, sans-serif">"""
        ]
        positions = (309, 427, 547, 683, 814, 960)
        text(30, 57, "篇名与行次", 21, dark, "start", 600)
        for x, tag in zip(positions, ("上文", "紧前一块", "比较处", "在", "下文", "再下一块")):
            text(x, 56, tag, 20, red if x == 547 else teal if x == 683 else dark, "middle", 600)
        grid = [
            ("耶律迪烈王", "28.2–7", "028-335", K, D, W, R, "057-220-341"),
            ("太山与永清", "19 · 跨刊本栏", F, K, D, W, R, "057-220"),
            ("耶律玦", "34.45–50", "?-?-341", K, Q, W, R, "065-220"),
            ("耶律娘子", "9.7–11", F, K, "∅", W, R, "057-220"),
            ("萧仲恭", "43.20–25 · 据图", F, K, Q, W, D, "218-341"),
            ("韩敌烈", "22 · 据摹写", "", F, D, W, "N", "B"),
            ("耶律贵", "18 · 据摹写", "", "F?", D, W, "N", "B"),
        ]
        for i, (who, line, *args) in enumerate(grid):
            y = 113 + i * 98
            bar = y - 46
            out.append(
                f'<path d="M26 {bar} H1053" stroke="#c9cfc7" stroke-width="{2 if i in (0, 5) else 1}"/>'
            )
            text(30, y - 6, who, 23, dark, "start", 600)
            text(30, y + 24, line, 17, teal, "start")
            for j, (x, v) in enumerate(zip(positions, args)):
                col = red if j == 2 else teal if j == 3 else dark
                if v in {"N", "B", "F?", "∅"}:
                    text(x, y + 5, {"N": "诸翁", "B": "B", "F?": "亲属？", "∅": "∅"}[v], 25, col)
                elif v:
                    block(v, x, y - 8, 26 if len(v) > 3 else 34, col)
                if v:
                    text(
                        x,
                        y + 37,
                        {"N": "首字有异", "B": "形近 139-098-151", "F?": "比照 F", "∅": "不加字"}.get(
                            v, v.replace("?", "□")
                        ),
                        14,
                        col,
                    )
        text(
            30,
            791,
            "D = 162-067　　Q = 026-244-334　　F = 162-339-033　　W = 189-122",
            19,
            dark,
            "start",
            600,
        )
        text(
            30,
            827,
            "按原字号重排。∅ 表示前后直接相接，□ 表示缺字。末两行“亲属”与 D 直接相邻。",
            17,
            teal,
            "start",
        )
        return "\n".join(out + ["</g></svg>", ""])

    if nu:
        out[:] = [
            """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 767" width="1120" height="767" role="img" aria-labelledby="t d">
<title id="t">墓与方位之间的几种字序</title>
<desc id="d">按编号从左至右排。《奴》墓后有 B，《回琏》墓带词尾直接接南院。两例不同的山名和一个 A 字作对照。</desc>
<rect width="1120" height="767" fill="#faf8f1"/>
<rect x="549" y="16" width="154" height="682" rx="8" fill="#e1eee8"/>
<g font-family="PingFang SC, Noto Sans CJK SC, Microsoft YaHei, sans-serif">"""
        ]
        text(36, 49, "篇名与行次", 21, dark, "start", 600)
        text(396, 49, "上文", 21, dark, "middle", 600)
        text(626, 49, "比较位置", 21, teal, "middle", 600)
        text(893, 49, "紧随的两块", 21, dark, "middle", 600)
        b = "139-098-151"
        for i, (name, line, seq) in enumerate(
            [
                (
                    "耶律奴",
                    "4.9–13",
                    [
                        ("071-154", "王之"),
                        ("133-018", "墓？"),
                        (b, "B"),
                        ("247-341-311-131", "H"),
                        ("006-140", "山之"),
                    ],
                ),
                (
                    "萧回琏",
                    "20.23–26",
                    [
                        None,
                        ("082.1-172-236", "诸翁"),
                        (b, "B"),
                        ("247-144-112-257", "山名前块"),
                        ("006-205", "山于"),
                    ],
                ),
                (
                    "萧胡睹堇",
                    "30.23–26",
                    [
                        None,
                        ("082.1-172-236", "诸翁"),
                        ("189-098-151", "A"),
                        ("247-144-257", "山名前块"),
                        ("006-140", "山之"),
                    ],
                ),
                (
                    "耶律玦",
                    "35.4–8",
                    [("374", "太"), ("180-140", "师之"), (b, "B"), ("001", "北"), ("131-236", "院")],
                ),
                (
                    "萧回琏",
                    "21.3–7",
                    [
                        ("374", "大"),
                        ("071-154", "王之"),
                        ("133-018-205-339", "墓＋格尾"),
                        ("364", "南"),
                        ("131-236", "院"),
                    ],
                ),
                (
                    "故耶律氏",
                    "16.7–10",
                    [
                        None,
                        ("150-235-169-154", "宰相之"),
                        (b, "B"),
                        ("151-069-311-222", "P"),
                        ("171-051-123", "掩（吴本）"),
                    ],
                ),
            ]
        ):
            y = 67 + i * 106
            out.append(f'<path d="M28 {y} H1092" stroke="#b2c3b8"/>')
            text(36, y + 45, name, 24, dark, "start", 600)
            text(36, y + 79, line, 18, "#476460", "start")
            for col, cell in enumerate(seq):
                if cell is None:
                    continue
                code, gloss = cell
                c = teal if code == b else red if col == 2 or code == "133-018" else dark
                x = [304, 457, 626, 804, 991][col]
                block(code, x, y + 39, 28 if code.count("-") > 1 else 35, c)
                text(x, y + 92, gloss, 19, c, "middle", 600 if c != dark else 400)
        text(
            35,
            740,
            "按录文从左向右重排。空白表示未列前文。末行“掩”据吴英喆 2005 年引文。",
            19,
            "#476460",
            "start",
        )
        return "\n".join(out + ["</g></svg>", ""])
    for x, h, c in [
        (121, "碑 名", dark),
        (316, "左邻", dark),
        (489, "B", teal),
        (690, "P", red),
        (914, "下文", dark),
    ]:
        text(x, 50, h, 22, c, "middle", 600)
    for i, (name, line, left, gloss, after) in enumerate(OBS):
        y = 65 + i * 125
        out.append(f'<path d="M30 {y} H1030" stroke="#afc0ba"/>')
        text(38, y + 54, name, 25, dark, "start", 600)
        text(38, y + 88, line, 19, "#476460", "start")
        block(left, 316, y + 49, 37 if i == 2 else 30, dark)
        text(316, y + 105, gloss, 19)
        block("139-098-151", 489, y + 49, 30, teal)
        text(489, y + 105, "139-098-151", 18, teal)
        block("151-?-311-?" if i == 2 else "151-069-311-222", 690, y + 49, 30, red)
        text(690, y + 105, "151-?-311-?" if i == 2 else "151-069-311-222", 18, red)
        text(914, y + 67, after, 19 if i == 2 else 24)
    text(
        38, 478, "据编号重排，左至右。问号标出读法存疑处，不表示石面完全缺失。", 19, "#49645f", "start"
    )
    return "\n".join(out + ["</g></svg>", ""])


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[2:] not in ([], ["--nu"], ["--gather"]):
        raise SystemExit(__doc__)
    f = Path(sys.argv[1])
    if (
        hashlib.sha256(f.read_bytes()).hexdigest()
        != "3e164843a3f04b9f89b533a8cb87141b0ee72661b035a4229cb6f58934d44eba"
    ):
        raise ValueError("Different font. See NOTICE.md")
    nu = "--nu" in sys.argv[2:]
    sys.path.insert(0, str(ROOT))
    gather = "--gather" in sys.argv[2:]
    (ROOT / "docs" / ("gather.svg" if gather else "nu.svg" if nu else "burial.svg")).write_text(
        make(f, nu, gather), encoding="utf8"
    )
