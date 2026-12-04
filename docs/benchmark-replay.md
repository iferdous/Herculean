# Pinned Herculean audit replay

The verified Hugging Face revision is [`16b87963c31c4ba02b60efd27efdcc824b8cee01`](https://huggingface.co/datasets/TheFinAI/Herculean/tree/16b87963c31c4ba02b60efd27efdcc824b8cee01). It contains **157 filing folders and 362 assertion rows**. The published dataset card says 158 filings and 4,959 assertions. The download has 158 unique accessions in the labels, because two accessions share the same folder name. All results here use the downloaded inputs. The labels, XBRL files, and per-filing review queue are kept locally under gitignored `data/`. [Dataset card and license](https://huggingface.co/datasets/TheFinAI/Herculean) · [Benchmark citation](https://arxiv.org/abs/2605.14355)

## What the engine recovered

| Observed family | Labels | In scope | Recovered | Scope |
| --- | ---: | ---: | ---: | --- |
| DQC 0126, non-dimensional calculations | 110 | 110 | **81** | Match filing folder, tagged concept, non-dimensional reporting period, canonical USD unit, and exact reported value. All 81 reproduced the labelled child sum. |
| DQC 0015, negative values | 116 | 13 | **13** | Published 2023 US-GAAP concept catalog, supported suffixes and units, undimensioned facts. |
| DQC 0117, stock-class preview | 136 | 65 | **16** | All 16 reproduced the labelled member sum. 32 skipped and 17 had no matching calculation. |

The 29 unrecovered DQC 0126 labels break down into **28 skipped calculations and 1 missing matching calculation**. The test checks whether the engine found a failure on the same reported fact and whether it computed the same sum. All available folders carry at least one label, and the snapshot does not enumerate all valid checks. The run measures label recovery. [XBRL US DQC 0126](https://xbrl.us/data-rule/dqc_0126/)

The DQC 0117 preview covers five USD concepts on the largest axis in the downloaded labels, `StatementClassOfStockAxis`. It requires one flat, locally defined stock-class axis on a primary statement and usable facts for every declared member in the same entity, period, and unit. It skips missing or conflicting member facts. Multi-axis tables, nested members, cross-role relationships, and the 71 labels from other axes are outside the preview. As an example, Ethema Health’s 2023 10-K carries comparative 2022 `PreferredStockValue` of **$40,000** on an undimensioned fact and **$400,000** on the declared Series B member. The comparison gives a reviewer the two tagged facts to inspect before aggregating preferred stock. [Original SEC filing](https://www.sec.gov/Archives/edgar/data/792935/000190359624000279/grst_10k.htm) · [Stock-class receipt](measurements/stock-class-preview.json) · [XBRL US DQC 0117](https://xbrl.us/data-rule/dqc_0117/)

## Follow the NFiniTi sign discrepancy

The FY 2023 cash-flow statement reports **$17,507 used** in operating activities. It displays a net loss of **$17,663** and an increase in accounts payable of **$156**. These displayed values add to **−$17,507**. The calculation linkbase gives the tagged net-loss value a weight of **−1**, so the machine recomputation is **(−17,663 × −1) + 156 = +17,819**. The engine flags a **$35,326** absolute gap against **$1.50** of combined rounding tolerance. The comparative year shows a second occurrence in the same role.

A financial data team can inspect the flagged tag and its calculation link before publishing a derived cash-flow number. The review finding points to the tagged parent, reporting period, and two contributing facts. A fresh EDGAR import matched the benchmark bundle hash and recovered the same finding. Reimporting the accession reused the existing record. [Original 10-K](https://www.sec.gov/Archives/edgar/data/1544400/000147793224000456/aoix_10k.htm) · [Live import receipt](measurements/edgar-nfiniti.json) · [Public audit trace](https://iferdous.github.io/Herculean/?case=10k-aoix-20231031)

## Parser and pipeline evidence

- Before adding legacy XML support, the loader accepted **155 of 157** folders. It now parses all **157** and reads **210,075** facts. On the Apple M3, median parsing time was **44.915 ms** and p95 was **160.120 ms**, after inputs were read into memory.
- Across all available filing contexts, the engine emitted **11,061 passes, 569 failures, and 18,000 coverage skips**. These totals include periods and roles outside the DQC label replay.
- The pre-flagged batch recorded **122 review**, **35 inconclusive**, **0 clear**, and **0 invalid**. The stock-class preview moved two filings from inconclusive to review. The baseline was **120 review** and **37 inconclusive**. [Queue comparison](measurements/stock-class-preview.json)

[Parser and queue receipt](measurements/herculean-parser-m3.json) · [Label recovery receipt](../frontend/src/benchmark-data.json)

## Why calculations skip

The replay skipped **18,000 of 29,630 checks (60.75%)**. The table counts the first blocker for each check. A missing child means the engine found no comparable fact. The dimension code identifies cases where a usable child exists in the same period and otherwise compatible scope with extra dimensions. Whether those facts can be added is a separate check.

| First blocker | Checks | Share of skips |
| --- | ---: | ---: |
| `missing_child` | 15,514 | 86.19% |
| `other` | 1,331 | 7.39% |
| `unsupported_dimension` | 1,155 | 6.42% |
| `unresolved_concept` | 0 | 0.00% |
| `conflicting_duplicate` | 0 | 0.00% |
| `cyclic` | 0 | 0.00% |
| `invalid_arc` | 0 | 0.00% |
| `ambiguous_weights` | 0 | 0.00% |

The JSON receipt preserves all 313 underlying descriptions for `other`. The largest single description is “parent value is nil, unsupported, or ambiguous.” [Machine-readable receipt](measurements/skip-reasons.json)

```bash
python scripts/evaluate_calculation_coverage.py data/herculean/auditing_env/XBRL
```

## Manual review of 20 failed calculations

The fixed seed sampled 20 of the 569 failures across all contexts and roles. Four reproduced an independently labelled DQC 0126 failure, 14 traced to the calculation links, and two need human review. The sample identified zero engine artefacts. Here, `true_violation` means the exact tagged value and linked sum were independently corroborated by a DQC label. A `linkbase_quirk` means the published presentation reconciles or explains the discrepancy with the links. These verdicts concern individual tagged calculations. Filing-wide accuracy remains unmeasured.

| Filing | Rule | Reported → linked sum | Verdict | Evidence |
| --- | --- | ---: | --- | --- |
| [10k-ncmi-20231228](https://www.sec.gov/Archives/edgar/data/1377630/000137763024000042/ncmi-20231228.htm) | CALC_SUM | 32,600,000 → −17,800,000 | `linkbase_quirk` | The rendered cash flows include $49.5M in reconsolidated cash, $0.3M in asset-sale proceeds and $0.6M in equity-investment proceeds absent from the linked sum. |
| [10k-bnft-20211231](https://www.sec.gov/Archives/edgar/data/1576169/000156459022008597/bnft-10k_20211231.htm) | CALC_SUM | 362,372,000 → 283,179,000 | `linkbase_quirk` | The balance sheet separately presents $79,193,000 in redeemable preferred stock, which exactly bridges the linked sum. |
| [10k-sci-20211231](https://www.sec.gov/Archives/edgar/data/89089/000008908922000012/sci-20211231.htm) | CALC_SUM | 803,252,000 → −242,248,000 | `linkbase_quirk` | The linked sum includes only income-tax expense, and the rendered $1,045,500,000 in pretax income exactly bridges the gap. |
| [10q-gmgi-20220131](https://www.sec.gov/Archives/edgar/data/1437925/000147793222001246/gmgi_10q.htm) | CALC_SUM | 78,964 → 1,616,112 | `linkbase_quirk` | The signed cash-flow rows add to $78,964, while the linkbase reverses the displayed directions of net income and receivables. |
| [10q-celz-20240930](https://www.sec.gov/Archives/edgar/data/1081938/000165495424014287/isdr_10q.htm) | CALC_SUM | −970,032 → 5,872,262 | `needs_human_review` | Restoring the displayed negative sign of net loss moves the sum to −$1,840,788, leaving a discrepancy with −$970,032 reported. |
| [10q-gmgi-20220131](https://www.sec.gov/Archives/edgar/data/1437925/000147793222001246/gmgi_10q.htm) | CALC_SUM / DQC.US.0126.9590 | −3,395,318 → 3,395,318 | `true_violation` | The pinned DQC label has the same reported value and calculated sum, with three negative payment facts given −1 weights. |
| [10k-emn-20231231](https://www.sec.gov/Archives/edgar/data/915389/000091538924000016/emn-20231231.htm) | CALC_SUM | −4,000,000 → −15,000,000 | `linkbase_quirk` | The OCI tax note presents an $11M translation adjustment omitted from the links, which reconciles the subtotal. |
| [10q-vadp-20230331](https://www.sec.gov/Archives/edgar/data/1700849/000118518523000526/vado20230331_10q.htm) | CALC_SUM | 7,371,452 → 8,993,327 | `linkbase_quirk` | Replacing the linked $2,464,246 notes payable with the displayed $842,371 current related-party loans reconciles the subtotal. |
| [10q-king-20231231](https://www.sec.gov/Archives/edgar/data/1374881/000147793224000736/0001477932-24-000736-index.htm) | CALC_SUM / DQC.US.0126.9590 | −51,805 → 61,155 | `true_violation` | The pinned DQC label has the same reported value and calculated sum, and the negative net loss is reversed by its arc. |
| [10k-nmrk-20211231](https://www.sec.gov/Archives/edgar/data/1690680/000169068022000011/nmrk-20211231.htm) | CALC_SUM / DQC.US.0126.9590 | −300,897,000 → 1,655,371,000 | `true_violation` | The pinned DQC label independently identifies the same 2021 adjusted-net-income fact with the same linked sum. |
| [10k-grst-20231231](https://www.sec.gov/Archives/edgar/data/792935/000190359624000279/grst_10k.htm) | CALC_SUM | −72,184 → −1,996,597 | `linkbase_quirk` | The displayed operating cash flow of −$530,157 and investing cash flow of +$2,454,570 are both absent from the linked sum and together bridge it. |
| [10q-uhal-20230930](https://www.sec.gov/Archives/edgar/data/4457/000000445723000084/uhal-20230930.htm) | CALC_SUM | 815,487,000 → 788,395,000 | `linkbase_quirk` | The segment disclosure includes $27,092,000 of equity in subsidiary earnings absent from the linked revenues less costs. |
| [10q-rcat-20221031](https://www.sec.gov/Archives/edgar/data/748268/000155479522000405/rcat1215form10q.htm) | CALC_SUM / DQC.US.0126.9590 | 1,295,824 → 694,581 | `true_violation` | The pinned DQC label has the same reported value and calculated sum, and the linked sum omits the separately displayed $601,243 lease liability. |
| [10q-sbux-20230101](https://www.sec.gov/Archives/edgar/data/829224/000082922423000017/sbux-20230101.htm) | CALC_SUM | 27,978,400,000 → 19,962,800,000 | `linkbase_quirk` | The comparative balance sheet includes an $8,015,600,000 operating lease right-of-use asset absent from the linked sum. |
| [10k-opad-20211231](https://www.sec.gov/Archives/edgar/data/1825024/000095017022002999/opad-20211231.htm) | CALC_SUM | 143,220,000 → 143,215,000 | `linkbase_quirk` | The EPS note includes 5,000 dilutive restricted-stock-unit shares absent from the linked sum. |
| [10q-rcat-20221031](https://www.sec.gov/Archives/edgar/data/748268/000155479522000405/rcat1215form10q.htm) | CALC_SUM | 5,439,421 → 6,189,246 | `linkbase_quirk` | The links include a $749,825 lease amount shown below the current-liabilities subtotal on the balance sheet. |
| [10q-gevi-20240331](https://www.sec.gov/Archives/edgar/data/894556/000164033424000811/gevi_10q.htm) | CALC_SUM | −176,905 → 530,317 | `linkbase_quirk` | Retaining the displayed negative sign of the $353,611 net loss exactly reconciles the linked operating cash flow. |
| [10q-celz-20240930](https://www.sec.gov/Archives/edgar/data/1081938/000165495424014287/isdr_10q.htm) | CALC_SUM | −12,153,213 → −12,917,589 | `linkbase_quirk` | Including both displayed preferred classes and using the displayed treasury and OCI signs adds exactly $764,376 to the linked sum. |
| [10q-uhal-20230930](https://www.sec.gov/Archives/edgar/data/4457/000000445723000084/uhal-20230930.htm) | CALC_SUM | 15,211,493,000 → 14,784,714,000 | `linkbase_quirk` | The segment disclosure includes $426,779,000 of investment in subsidiaries absent from the linked asset sum. |
| [10k-nmrk-20211231](https://www.sec.gov/Archives/edgar/data/1690680/000169068022000011/nmrk-20211231.htm) | CALC_SUM | −1,159,815,000 → −836,391,000 | `needs_human_review` | The rendered comparative subtotal and stored tag have opposite signs, so a single arithmetic reconciliation leaves the tagging issue open. |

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
