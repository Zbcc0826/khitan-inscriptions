"""Extract Han contexts with explicit exclusions and approximate genre labels."""

import html
import re
from collections import Counter

from hanc import R

HAN = r"[\u3400-\u9fff\U00020000-\U000323af]"


def trans(name):
    return {
        ln.split()[0]: ln.split()[1]
        for ln in (R / (name + "c.txt")).read_text().splitlines()
        if ln and not ln.startswith("#") and len(ln.split()) >= 2
    }


ST = trans("st")
# use forms current in epigraphic Chinese, do not silently convert ambiguous types
ST.update(
    dict(
        后="后",
        于="于",
        余="余",
        云="云",
        征="征",
        里="里",
        制="制",
        并="并",
        卷="卷",
        台="臺",
        历="歷",
        舍="舍",
        致="致",
        范="范",
        发="發",
        干="干",
        复="復",
        志="志",
        御="御",
        向="向",
        为="爲",
        只="只",
        郁="郁",
        准="準",
        丰="豐",
        几="幾",
        钟="鐘",
        才="才",
    )
)


def trad(s):
    return "".join(ST.get(ch, ch) for ch in s)


def strip(s):
    for _ in range(4):
        s = re.sub(r"（[^（）]*）|\([^()]*\)|〈[^〈〉]*〉", "", s)
    return s


def textq(i):
    f = R / ({9: "RenQW.html", 10: "DaoQW.html"}.get(i, "QL%02d.html" % i))
    s = f.read_text()
    return (
        html.unescape(
            re.sub("<[^<>]+>", "", s.split("<article")[-1].partition(">")[2].split("</article>")[0])
        )
        .replace("\u3000", "")
        .replace(" ", "")
    )


def one(s):
    return "".join(re.findall(HAN, trad(s)))


def corpus():
    a = []
    for i in range(1, 14):
        for k, t in enumerate(textq(i).split("○")):
            if not t or not t.strip():
                continue
            t = t.strip()
            x = t.split("\n", 1)
            if len(x) < 2:
                continue
            tt = strip(x[0])
            group = (
                "stone"
                if re.search("墓|誌|志銘|神道|碑|塔銘|幢|哀冊|哀册|葬|銘|铭|石刻|刻石|题名|哀辭|誄", tt)
                else "office"
                if re.search(
                    "詔|制|诏|册|诰|谕|敕|状|告|令|文書|表|牒|奏|启|上[书言]|谏|請|疏|议|书|判|榜|文告|通|議|策|旨|對|对|契|批",
                    tt,
                )
                else "other"
            )
            if "道宗皇帝哀册" in tt or "宣懿皇后哀册" in tt:
                group = "excluded"
            b = strip(x[1]).replace("■", "，").replace("□", "，")
            phrases = [trad(q) for q in re.findall(HAN + "+", b)]
            if not phrases:
                continue
            a.append((i, k, tt, group, phrases))
    return a


def getcn():
    return [(i, j, h, g, words) for i, j, h, g, words in corpus() if g != "excluded"]


def rawtoyo():
    s = (R / "DaoQW.html").read_text().splitlines()
    return {
        n: [one(strip(re.sub("<[^>]+>", "", s[i - 1]))) for i in ir]
        for n, ir in [("D", range(56, 62)), ("X", range(65, 68))]
    }


def countcp(cor):
    return Counter("".join("".join(p) for i, j, h, g, p in cor))


def labelzh(cor):
    freq = countcp(cor)
    add = "".join("".join(p) for p in rawtoyo().values())
    return sorted(set(x for x, k in freq.items() if k >= 4) | set(add))


if __name__ == "__main__":
    d = corpus()
    for g in ["all", "stone", "office", "other", "excluded"]:
        a = [r for r in d if r[3] == g or g == "all"]
        cc = countcp(a)
        print(g, len(a), sum(cc.values()), len(cc), " ".join(x for x, y in cc.most_common(20)))
    print(len(labelzh(d)), [(i, j, k, g) for i, j, k, g, p in d if g == "excluded"])
    for n, z in rawtoyo().items():
        print(n, [(len(s), s[:6], s[-7:]) for s in z])
    for i in range(1, 14):
        print(i, len(textq(i)), textq(i)[:15])
