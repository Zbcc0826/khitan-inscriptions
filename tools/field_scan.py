"""Repeat a visual search across all registered scan pages with fixed multi-scale queries."""

import csv
from argparse import ArgumentParser
from collections import defaultdict
from contextlib import ExitStack

import pymupdf as fitz
from tiles_scan import HEAD, reader, scan, selected_queries, widths

from khitan.core import DATA, LOCAL, atomic, index, read, require, write
from khitan.sources import checked, selected


def survey(source, queries, pages):
    counts = defaultdict(int)
    top = defaultdict(list)
    with source.open(encoding="utf8") as f:
        for t in csv.DictReader(f, delimiter="\t"):
            word = t["word"]
            if word not in queries:
                continue
            key = t["ref"], int(t["page"]), word
            counts[key] += 1
            require(counts[key] == int(t["n"]) <= 7, key)
            top[word].append(t)
    summary = []
    for k, p in pages:
        for w in queries:
            summary.append(dict(ref=k, page=p, word=w, windows=counts[k, p, w]))
    peak = []
    for w, n in queries.items():
        ranked = sorted(
            top[w], key=lambda t: (-float(t["score"]), t["ref"], int(t["page"]), int(t["n"]))
        )
        for pos, r in enumerate(ranked, 1):
            if (n == 0 and float(r["score"]) <= 0) or (n and pos > n):
                break
            peak.append(dict(rank=pos, **r))
    require(sum(r["windows"] for r in summary) == sum(map(len, top.values())), "Unregistered page")
    return {"survey": summary, "peak": peak}


def process(pages, folder, words):
    books = index(selected("gather-scan"), "id")
    model = reader(None)
    with (
        ExitStack() as stack,
        atomic(folder / "field.tsv") as temp,
        temp.open("w", encoding="utf8", newline="") as f,
    ):
        wr = csv.writer(f, delimiter="\t", lineterminator="\n")
        wr.writerow(HEAD)
        docs = {}
        for i, (ref, page) in enumerate(pages):
            if ref not in docs:
                docs[ref] = stack.enter_context(fitz.open(checked(books[ref])))
            for row in scan(docs[ref], model, [(page, widths(ref, page))], words):
                wr.writerow([ref, *row])
            if i % 100 == 0:
                print(i + 1, ref, page, flush=True)


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("study", choices=["virtue", "fortune", "season", "affairs"])
    cli.add_argument("--reuse", action="store_true", help="Read local field.tsv.")
    args = cli.parse_args()
    base = DATA / "studies" / args.study
    folder = LOCAL / args.study
    folder.mkdir(parents=True, exist_ok=True)
    terms = read(base / "terms.tsv")
    words = selected_queries([t["word"] for t in terms])
    queries = {r["word"]: int(r["top"]) for r in terms if r["top"]}
    pages = sorted((r["ref"], int(r["page"])) for r in read(DATA / "studies/gather/pages.tsv"))
    if not args.reuse:
        process(pages, folder, words)
    for key, rows in survey(folder / "field.tsv", queries, pages).items():
        name = key + ".tsv"
        write(folder / name, rows)
        print(name, len(rows))
        if (base / name).exists():
            require(read(base / name) == read(folder / name), "Check local results for " + name)


if __name__ == "__main__":
    main()
