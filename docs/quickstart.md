# Khitan inscriptions · reproducible research kit

This is a working edition with testable hypotheses. **This project does not accept participation by Claude or Claude-backed tools.** Read the [agent guide](../AGENTS.md), [contribution policy](../CONTRIBUTING.md), [license](../LICENSE) and [third-party notices](../NOTICE.md) first.

Run from the repository root using Python 3.10 or later. The public database contains 221 inventory entries, 645 sources, 1,107 links, 249 image records, 2,325 change records and an alignment of the Yelü Zhun large-script epitaph. An entry may be a part, an alias, a disputed object or a control. Count objects only after checking relationships.

~~~sh
python3 -m khitan verify
python3 -m khitan build
python3 -m khitan --pretty item sm23
python3 -m khitan evidence Gao 15 15
python3 -m khitan search A976 --script large
python3 tools/zhun_check.py
python3 -m unittest discover -s tests
~~~

Outputs are local. Files under `local/` never belong in a public commit. A plain `build` replaces the selected project database with the public tables. Use `--db local/other.sqlite` before the subcommand to preserve another build. SQLite tables include `items`, `sources`, `images`, `links`, `changes`, `units`, `cells` and the views `corpus` and `bibliography`.

## Rebuild continuous small-script texts

Check the rights to each source. Use lawfully obtained copies matching [this manifest](../data/corpus/sources.lock.tsv), or explicitly request the three public downloads. No credentials, OCR service or AI key are needed. On macOS or Linux with Python 3.12, run

~~~sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-small.txt
python -m khitan fetch small --curl
python -m khitan rebuild
python -m khitan build --layer extended
python -m khitan search "280 262 119" --across
python -m khitan freq --width 2 --limit 5
python -m khitan study burial
python -m khitan study nu
python -m khitan study fortune
python -m khitan study season
python -m khitan study all
python -m unittest discover -s tests
~~~

The search returns Dao 30.31 and Ren 24.1. Without `--across` it returns only Ren. `extended` contains 21,234 slots, 19,977 complete blocks, 25 textual units and 21 holdout groups. A hyphen separates signs within a block. A space separates blocks. `?` matches one sign or placeholder. `□` denotes a missing sign. `※` denotes an unmapped sign. Numeric strings preserve leading zeroes. The matcher never skips a gap. Hypotheses are separated from edited readings.

## A pair of long blocks

The [proposed reading](fortune.md) links two blocks after “misfortune and blessing” in UMR 32 with two after “four seasons” in Xiang 34.17–18. They differ at two of nine signs. The second inscription is disputed. Compare [the visual controls and failed tests](season.md) before using this as evidence. The initial UMR example is outside the 25 continuous texts.

The public SQLite file already includes all `fortune_*` and `season_*` tables. After adding your own witness, inspect `season_pairs` in the JSON output of `screen --scope added`. Each match has five signs followed by four, with at most one substitution per block relative to the UMR sequence. `c_pos` and `d_pos` are one-based. Check missing text, the original plate and reused source editions before counting a match.

## Where does “matters” end?

Wu, Jiruhe and Peng already glossed both passages as “matters”. We tentatively align Zhun 19.21–23 with `262-244-254` and 30.23–26 with `262-244-254-341`. The proposed boundary after the third sign is more robust than the reading of the fourth. In the reference set, 23 blocks end in 254-341, but none has four signs. The final sign in Nu 16 remains unresolved. The [conditional reading -er](er.md) depends on an earlier proposal to treat 269 and 341 as variants. Keep their glyph labels distinct and compare the 3,187 controls with the same-page cases. See the [comparison](affairs.md), [spacing measurements](spacing.md) and [shape filter](filter.md). Run `python3 -m khitan study affairs` after rebuilding, or `python3 -m unittest discover -s tests -p test_affairs.py` offline. For new small-script data inspect `affairs_windows` and `hits`. Count Hongyong, Nu, Renxian and Zhonggong as previously inspected even when using new editions. Match the large-script forms visually across editions. Private codes are local to the source font.

## Add an independent witness

Copy [small.json](../examples/small.json) or [large.json](../examples/large.json) into `local/` and replace the synthetic example. Use a new `id` and the same `group` for a re-edition of the same object. Set `scope` to `excerpt` or `full` for actual text. Preserve an edition, locator, attribution and rights. A new object may omit `item`. One array element is one written block or one large-script position.

~~~sh
python -m khitan add local/my-edition.json --check
python -m khitan add local/my-edition.json
python -m khitan --db local/experiment.sqlite build --with-local --layer extended
python -m khitan --db local/experiment.sqlite screen --scope added
python -m khitan --db local/experiment.sqlite search "119" --scope added
~~~

Drop `--layer extended` if working only on your additions. For large script use `search A976 --script large --scope added`. `screen` tests small-script motifs. `study` always uses the frozen reference snapshots. Never present a synthetic example, repeated rubbing or reprint as an independent confirmation. Report alternative interpretations, negative controls and incomplete access. See [research notes](research.md), [image reproduction](vision.md), the [focus-particle candidate](119.md), the [burial-place hypothesis](burial.md) and [the Yelü Nu comparison](nu.md).

## Find a shape on an untranscribed page

Optional CPU workflow for a local PDF. Use the same Python 3.12 environment. The [label table](../data/studies/finder/classes.tsv) lists the searchable shapes. Label 2 groups three possible readings, including 139-098-151. Label 13 looks for 119. No source files are sent to a server.

~~~sh
python -m pip install -r requirements-finder.txt
python tools/kss_finder.py --pdf local/my.pdf --first 1 --last 1 --labels 1,2,3,13 --run trial
~~~

Review `local/finder/trial/ranking.tsv` and the PNG contact sheets. The PDF coordinates start at the top left, in points. Each new run needs a fresh name. The program proposes positions even on unrelated pages. Check the surrounding inscription by eye, retain damaged readings and document misses. See [retraining and rank checks](finder.md) for two runs with different results on the same pages.
## Who was at the funeral?

[Seven aligned passages](gather.md) test whether `162-067 189-122` can describe people being present together. One predicted gap was wrong and one remains unresolved. Run `python3 -m khitan study gather` after rebuilding `extended`. For additional PDFs use `python3 tools/gather_cv.py --pdf local/my.pdf` with the finder dependencies. Start from `local/gather/input/recheck/DW.tsv` and check the images yourself. [False detections in our runs](../data/studies/gather/review.tsv) include Chinese commentary and signs in adjacent columns. Treat both presence and place-name readings as open questions.

## Search by small-script signs

Use [the 470-sign search tool](tiles.md) with your own PDF. Install `requirements-finder.txt` in a Python 3.12 virtual environment, then run `python tools/tiles_scan.py --pdf local/my.pdf --words 162-362-118-262 339-235 --run han1`. Use CWJ codes from [the mapping](../data/corpus/codepoints.tsv). Check page coordinates and thumbnails in `local/tiles/user/han1/`. No remote inference or model download. The scores are uncalibrated. `python3 tools/tiles_check.py` recounts the held-out experiment without a neural runtime.

### Names and appointments

[What did the emperor have composed?](ling.md) compares a fragment with parallel passages elsewhere. The new loan interpretation failed its narrow prediction. See [endings](endings.md) for variant spellings, competing analyses and all rejected windows. After building the extended layer, run `python3 -m khitan study ling`. For the visual checks, the optional tools `ling_rows.py` and `ling_align.py` use requirements-vision, and `ling_vision.py` and `ling_scan.py` use requirements-finder. When importing new records, examine `ling_windows` and `ending_windows` in the `screen` output. Do not normalize away editorial supplements or line breaks.

### From a solitary sign to a phrase

Use [the single-sign reranker](block.md) on the output of `tools/tiles_scan.py`. It reduced the review burden from 113 to 35 boxes for 28 labelled occurrences of two signs in three texts. No positive 119 occurred in those test pages. [The Prince of Liang, line 16](virtue.md) has 119 after the established phrase ‘four virtues’. Restoring ‘all present’ across a print column break is tentative. The planned five-virtue parallel failed. Run `python -m unittest discover -s tests -p test_virtue.py` to check coverage and duplicate handling.
