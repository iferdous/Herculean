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

A financial data team can inspect the flagged tag and its calculation link before publishing a derived cash-flow number. The review finding points to the tagged parent, reporting period, and two contributing facts. The saved case in the frontend carries the same trace. [Original 10-K, cash-flow statement](https://www.sec.gov/Archives/edgar/data/1544400/000147793224000456/aoix_10k.htm) · [Filing documents and calculation linkbase](https://www.sec.gov/Archives/edgar/data/1544400/000147793224000456/0001477932-24-000456-index.htm)

## Parser and pipeline evidence

- Before adding legacy XML support, the loader accepted **155 of 157** folders. It now parses all **157** and reads **210,075** facts. On the Apple M3, median parsing time was **44.915 ms** and p95 was **160.120 ms**, after inputs were read into memory.
- Across all available filing contexts, the engine emitted **11,061 passes, 569 failures, and 18,000 coverage skips**. These totals include periods and roles outside the DQC label replay.
- The batch review queue recorded **120 review**, **37 inconclusive**, and **0 invalid** inputs. This is a flagged corpus. The queue demonstrates how to hold and investigate source evidence.
- On six selected files the offline Arelle run agreed on **1,274 reference records** and returned no reference-only records. The engine emitted **8,987 additional records** relative to that offline reference. The offline comparison therefore leaves full-corpus parser parity unverified.

[Parser and queue receipt](measurements/herculean-parser-m3.json) · [Label recovery receipt](../frontend/src/benchmark-data.json)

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

The batch command returns exit code 1 because the replay has review and inconclusive decisions. The evaluation writes `data/eval/latest.json`, which the local API serves to the **Evaluation** tab. The saved snapshots in the frontend expose the published aggregate evidence without a login.
