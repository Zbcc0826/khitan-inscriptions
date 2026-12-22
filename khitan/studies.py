"""Re-run exploratory research on named snapshots or test frozen motifs on a new edition."""

from collections import Counter

from . import affairs, burial, doubles, endings, focus, fortune, gather, ling, mask, nu, season
from .core import APP, CORPUS, LOCAL, position, read, require, write
from .database import load_layer
from .query import concordance, corpus


def pair_study():
    rows = read(APP / "pair_audit.tsv")
    changes = [r for r in rows if r["v5"] != r["applied"]]
    fixed = [r for r in changes if r["doc"] == "Gao"]
    require(len(fixed) == 9 and len(changes) == 154, "pair audit counts differ")
    answer = {}
    for layer in ("raw", "gao", "pair"):
        seq = load_layer(layer)
        table = {position(r): r["token"] for r in seq}
        for z in changes:
            edited = layer == "pair" or (layer == "gao" and z["doc"] == "Gao")
            expected = z["applied"] if edited else z["v5"]
            require(table[position(z)] == expected, f"wrong reading in {layer}: {z['loc']}")
        cnt = Counter(c for r in seq if r["ok"] == "1" for c in r["num"].split("-"))
        answer[layer] = {k: cnt[k] for k in ("174", "175")}
    require(answer["pair"] == {"174": 244, "175": 56}, "unexpected 174/175 count")
    return dict(
        changes=len(changes),
        gao=len(fixed),
        sites=Counter(r["doc"] for r in changes),
        readable_only=answer,
    )


def child_study(out):
    rows = load_layer("gao")
    tokens = {position(r): r["token"] for r in rows}
    groups = {r["doc"]: r["work"] for r in rows}
    attempts = list(mask.trials(tokens, groups))
    hidden = [r for r in attempts if r["known"] and r["length"] == 3]
    unknown = [r for r in attempts if not r["known"] and r["length"] >= 3]
    counts = mask.summary(hidden)
    require(
        [counts[k] for k in ("total", "correct", "wrong", "many", "none")] == [3908, 449, 57, 29, 3373],
        "masking regression",
    )
    choices = [r for r in unknown if r["status"] == "propose"]
    require([t["loc"] for t in choices] == ["Ye9.29"], "proposal regression")
    write(out / "trials.tsv", hidden)
    write(out / "gaps.tsv", unknown)
    return dict(counts=counts, proposals=choices, children=mask.compare(tokens))


def double_study(out):
    results, tests = {}, []
    for layer in ("base", "top1", "full"):
        mapped = [
            dict(
                r,
                numbers=r["num"],
                holdout=r["work"],
                edition_line=r["edition"],
                action="" if r["status"] in ("底表", "gao9", "swap", "swap+order") else r["status"],
                source=r["origin"],
            )
            for r in load_layer(layer)
        ]
        lines = doubles.rowset(mapped)
        e, f, m, g = doubles.stats(lines)
        write(out / (layer + "_four.tsv"), m)
        results[layer] = dict(
            double=len(e),
            pairs=len(f),
            offset_four=len(m),
            complete=sum(r["complete"] for r in m),
            ditto=len(g),
        )
        cases = [(layer, {}), (layer + ".excludeYZ", dict(omit=("Ye", "Zhong")))]
        if layer == "full":
            cases += [
                ("runs", dict(split=True)),
                ("parity", dict(phase=2)),
                ("same_mod4", dict(phase=4)),
                ("visible", dict(storage="实")),
                ("ditto", dict(storage="〃")),
                ("no_DX", dict(omit=("Dao", "Xuan"))),
                ("trim", dict(omit=("Dao", "Xuan", "Ye", "Zhong"))),
                ("no_JU", dict(omit=("JU",))),
                ("no_YE", dict(omit=("Ye",))),
                ("no_ZH", dict(omit=("Zhong",))),
                ("no_WU", dict(omit=("JU", "KC", "PC", "KL", "PU"))),
                ("no_DXWUYZ", dict(omit=("JU", "KC", "PC", "KL", "PU", "Dao", "Xuan", "Ye", "Zhong"))),
            ]
        for name, options in cases:
            tests.extend(dict(model=name, **t) for t in doubles.calc(lines, **options))
    write(out / "permutations.tsv", tests)
    p4 = {r["model"]: r["adj"] for r in tests if r["d"] == 4}
    require(
        results["full"]["offset_four"] == 11 and 0.058 < p4["same_mod4"] < 0.06,
        "double-block regression",
    )
    return {"layers": results, "adjusted_p_for_d4": p4}


def focus_study(out):
    rows = load_layer("extended")
    result = focus.run(rows, out)
    require(
        result["comparators"] == 308 and result["comparators_with_patterns"] == 1,
        "matched frequency results differ",
    )
    return {k: v for k, v in result.items() if k not in ("context119", "head262", "doc_controls")}


def run(name):
    require(__debug__, "Do not use -O for research checks")
    methods = {
        "pair": lambda out: pair_study(),
        "children": child_study,
        "343": double_study,
        "119": focus_study,
        "affairs": lambda out: affairs.run(load_layer("extended"), out),
        "fortune": lambda out: fortune.run(load_layer("extended"), out),
        "season": lambda out: season.run(load_layer("extended"), out),
        "ling": lambda out: ling.run(load_layer("extended"), out),
        "gather": lambda out: gather.run(load_layer("extended"), out),
        "nu": lambda out: nu.run(load_layer("extended"), out),
        "burial": lambda out: burial.run(load_layer("extended"), out),
    }
    selected = list(methods) if name == "all" else [name]
    return {k: methods[k](LOCAL / "studies" / k) for k in selected}


def screen(con, scope="added", doc=None):
    """Frozen hypotheses. No candidate in an added text is treated as a reference."""
    rows = corpus(con, "small", scope, doc)
    work = {d["holdout"] for d in read(CORPUS / "documents.tsv")}
    work.add("UMR")  # Manually inspected source used to form a hypothesis outside the frozen corpus.
    work.update(
        {"Hong", "Nu", "sm30", "sm32", "sm33", "Renxian", "D.CAL"}
    )  # Also inspected in published plates.
    groups = sorted({r["holdout"] for r in rows})
    hits = {}
    for key in (
        "280 262 119",
        "026 262 119",
        "027 262 119",
        "280-140 119",
        "119",
        "280 262",
        "026 262",
        "027 262",
        "262 067-222",
        "151-069-311-222",
        "151-?-311-?",
        "139-098-151 151-069-311-222",
        "139-098-151",
        "139-151-098",
        "189-098-151",
        "082.1-172-236",
        "081-172-236",
        "?-108-254 311-151-290",
        "133-018 139-098-151",
        "133-018 189-098-151",
        "133-018-205-339 364 131-236",
        "139-098-151 001 131-236",
        "162-067 189-122",
        "162-067-189-122",
        "026-244-334 189-122",
        "142-341 189-122",
        "340-127 162-067",
        "342-341",
        "343-341",
        "151-081-189 335-277",
        "151-082.1-189 335-277",
        "368 279-354",
        "262-244-254",
        "262-244-254-341",
        "262-244 254",
        "262-244 254-341",
        "133-051-174 262-244-254",
        "133-051-175 262-244-254",
        "340-244-254-341",
        "262-244-254-269",
        "262-244-254-252",
        "262-244-254-311",
        "262-244-254-347",
        "262-244-254-107",
        "340-244-254-269",
        "021-269",
        "244-269",
        "247-224-254-080-140",
        "067-366-349-348",
        "247-224-?-080-140 067-366-?-348",
    ):
        hits[key] = concordance(rows, "small", key, across=True)
    return dict(
        scope=scope,
        n=len(rows),
        groups=groups,
        known_groups=sorted(set(groups) & work),
        eligible_new_groups=sorted(set(groups) - work) if scope != "example" else [],
        hits=hits,
        season_pairs=season.screen(rows),
        affairs_windows=list(affairs.windows(rows)),
        ending_windows=list(endings.contexts(rows)),
        ling_windows=list(ling.windows(rows)),
        gather_windows=list(gather.observations(rows)),
        burial_windows=list(burial.classify(rows)),
        warning="由人工核查版本、反例、同物和套用关系。命中不证明释义。",
    )
