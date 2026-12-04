# Pinned Herculean audit replay

The verified Hugging Face revision is [`16b87963c31c4ba02b60efd27efdcc824b8cee01`](https://huggingface.co/datasets/TheFinAI/Herculean/tree/16b87963c31c4ba02b60efd27efdcc824b8cee01). It contains **157 filing folders and 362 assertion rows**. The published dataset card says 158 filings and 4,959 assertions. The download has 158 unique accessions in the labels, because two accessions share the same folder name. All results here use the downloaded inputs. The labels, XBRL files, and per-filing review queue are kept locally under gitignored `data/`. [Dataset card and license](https://huggingface.co/datasets/TheFinAI/Herculean) · [Benchmark citation](https://arxiv.org/abs/2605.14355)

## What the engine recovered

| Observed family | Labels | In scope | Recovered | Scope |
| --- | ---: | ---: | ---: | --- |
| DQC 0126, non-dimensional calculations | 110 | 110 | **81** | Match filing folder, tagged concept, non-dimensional reporting period, canonical USD unit, and exact reported value. All 81 reproduced the labelled child sum. |
| DQC 0015, negative values | 116 | 13 | **13** | Published 2023 US-GAAP concept catalog, supported suffixes and units, undimensioned facts. |
| DQC 0117, dimensional cross-check | 136 | 0 | — | Dimensional statement aggregation is outside current coverage. |

The 29 unrecovered calculation labels break down into **28 skipped calculations and 1 missing matching calculation**. The DQC rules and Herculean’s calculation replay use different coverage policies. The test checks whether the engine found a failure on the same reported fact and whether it computed the same sum. It does not establish complete DQC rule parity or authority to amend the filing. All available folders carry at least one label, and the snapshot does not enumerate all valid checks. Consequently the run establishes label recovery without claiming precision or a false-positive rate. [XBRL US DQC 0126](https://xbrl.us/data-rule/dqc_0126/) · [XBRL US DQC 0117](https://xbrl.us/data-rule/dqc_0117/)

## Follow the NFiniTi sign discrepancy

The FY 2023 cash-flow statement reports **$17,507 used** in operating activities. It displays a net loss of **$17,663** and an increase in accounts payable of **$156**. These displayed values add to **−$17,507**. The calculation linkbase gives the tagged net-loss value a weight of **−1**, so the machine recomputation is **(−17,663 × −1) + 156 = +17,819**. The engine flags a **$35,326** absolute gap against **$1.50** of combined rounding tolerance. The comparative year shows a second occurrence in the same role.

A financial data team can inspect the flagged tag and its calculation link before publishing a derived cash-flow number. The review finding points to the tagged parent, reporting period, and two contributing facts. A fresh EDGAR import matched the benchmark bundle hash and recovered the same finding. Reimporting the accession reused the existing record. [Original 10-K](https://www.sec.gov/Archives/edgar/data/1544400/000147793224000456/aoix_10k.htm) · [Live import receipt](measurements/edgar-nfiniti.json) · [Public audit trace](https://iferdous.github.io/Herculean/?case=10k-aoix-20231031)

## Parser and pipeline evidence

- Before adding legacy XML support, the loader accepted **155 of 157** folders. It now parses all **157** and reads **210,075** facts. On the Apple M3, median parsing time was **44.915 ms** and p95 was **160.120 ms**, after inputs were read into memory.
- Across all available filing contexts, the engine emitted **11,061 passes, 569 failures, and 18,000 coverage skips**. These totals include periods and roles outside the DQC label replay.
- The batch review queue recorded **120 review**, **37 inconclusive**, **0 clear**, and **0 invalid** inputs in the pre-flagged corpus.

[Parser and queue receipt](measurements/herculean-parser-m3.json) · [Label recovery receipt](../frontend/src/benchmark-data.json)

## Do real filings pass the queue?

The queue found **1,891 passing calculations** in nine of 10 separately selected EDGAR annual filings. The tenth produced no calculation checks. All 10 had coverage issues and zero findings, yielding **0 clear**, **0 review**, **10 inconclusive**, and **0 invalid**. Every accession was checked against the pinned benchmark’s 158 labelled accessions before the queue ran. The `clear` regression fixture verifies full clearance when checks pass and coverage is complete. This fixed EDGAR sample describes queue outcomes and leaves accuracy unmeasured. [EDGAR accession and coverage receipt](measurements/edgar-queue-sample.json) · [Clear-case regression](../tests/test_review_queue.py)

To reproduce, set `HERCULEAN_SEC_USER_AGENT` to your project name and contact email. Keep the pinned benchmark label CSV available for accession exclusion and use the rule catalog from the main replay below.

```bash
python scripts/evaluate_edgar_queue.py --output data/eval/edgar-queue-sample.json
```

## Compare tagged facts with Arelle

All **210,075 fact records** from the **157 filing folders** matched Arelle after loading the relevant SEC and FASB taxonomies offline. The comparison preserves duplicates and uses expanded concept name, context and unit IDs, exact stripped text, and the nil flag. Reference load errors are reported separately. This check covers fact extraction. Calculation semantics and complete XBRL conformance require separate validation. [Comparison receipt](measurements/arelle-corpus.json) · [Pinned taxonomy URLs and hashes](../scripts/arelle-taxonomies.json)

```bash
python scripts/fetch_arelle_taxonomies.py
taxonomy_packages=()
for package in data/taxonomy-packages/srt-*.zip data/taxonomy-packages/us-gaap-*.zip; do
  taxonomy_packages+=(--taxonomy-package "$package")
done
python scripts/compare_arelle.py --taxonomy-cache data/arelle-cache \
  "${taxonomy_packages[@]}" data/herculean/auditing_env/XBRL/10* \
  --strict --output data/eval/arelle-full.json
```

## Reproduce locally

With the installed Python package and Hugging Face CLI authorized, run from the project root.

```bash
python -m pip install -r requirements-benchmark.txt
python scripts/download_benchmark.py
python scripts/fetch_dqc_catalog.py
export HERCULEAN_SIGN_CATALOG=data/rules/dqc-us-0015-usgaap-2023.csv
python scripts/benchmark_parser.py data/herculean/auditing_env/XBRL \
  --output data/eval/parser.json
python scripts/evaluate_snapshot.py
herculean-review data/herculean/auditing_env/XBRL/10* \
  --output data/review/herculean-queue.json
```

The batch command returns exit code 1 because the replay has review and inconclusive decisions. The evaluation writes `data/eval/latest.json`, which the local API serves to the **Benchmarks** tab. The public site shows the saved aggregate evidence without a login.
