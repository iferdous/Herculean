# Validation and open gates

Engine version `0.1.0` includes the authorized 157-folder run, live EDGAR reproduction, and a public demo. GitHub’s historical preview tags identify published snapshots of this version. [Pinned corpus replay](benchmark-replay.md) · [Public demo](https://iferdous.github.io/Herculean/) · [Release archive](https://github.com/iferdous/Herculean/releases)

| Stage | Verified | Remaining scope |
| --- | --- | --- |
| 0 · Setup | Local Python environment, budget reservations, and verified Linux and macOS jobs | — |
| 1 · Parser | 157/157 folders parsed and 210,075 tagged fact records matched offline Arelle | Full taxonomy and XBRL conformance validation |
| 2 · Rules | 81/110 calculation labels recovered with the same sum, 16/65 stock-class labels recovered with the same sum, 13/13 eligible sign labels, and eight scoped balance controls | More dimensional axes, wider sign coverage, and representative negative controls |
| 3 · Storage | Live EDGAR import and replay of NFiniTi, date-preserving metadata, idempotent reimport, and 157-folder review queue | — |
| 4 · API | Structured errors, upload bounds, persistent cache, and small-to-large real filing timings | Concurrent load and hosted backend measurements |
| 5 · Explanations | XML pointer checks, a mocked under-cap request using the shipped adapter, over-budget refusal, and template fallback | Live opt-in provider evaluation |
| 6 · Demo | GitHub Pages, direct links to saved evidence, and desktop and mobile browser checks | Local API required for running new audits |
| 7 · Preview | Verified release, documented operator workflow, and Linux and macOS CI | — |

## Local measurements

On an Apple M3 with Python 3.13.7, **68 tests passed** and **88.46%** of executable lines across the Python package were covered. The entire-package CI gate is **87%** across Linux, macOS Intel and macOS ARM. The suite includes 256 generated filing bundles that vary signed weights, rounding precision, and missing children. [Per-package coverage receipt](measurements/full-package-coverage.json) · [CI workflow](https://github.com/iferdous/Herculean/actions/workflows/ci.yml)

The opt-in EDGAR tests fetch the original filings, register each bundle in a fresh DuckDB store, and verify exact audit results through FastAPI. NFiniTi’s 178 facts reproduce the **−$17,507** to **+$17,819** discrepancy, a **$35,326** gap at **$1.50** tolerance. American Electric Power exercises a **14,166-fact** submission and reproduces a long-term-debt calculation discrepancy. Both tests assert that reimport and a cached audit preserve the original evidence. [NFiniTi receipt](measurements/edgar-nfiniti.json) · [AEP SEC accession](https://www.sec.gov/Archives/edgar/data/4904/000000490422000024/0000004904-22-000024-index.htm)

Set `HERCULEAN_SEC_USER_AGENT` to your project name and contact email, then run the integration tests separately.

```bash
pytest -q -m integration tests/test_edgar_integration.py
```

A fresh GitHub clone of `v0.1.0-preview.2` installed through the README commands, reproduced the original and amended RTB decisions, and wrote the expected $4,000 finding to a batch queue. The source-backed fixtures run without Hugging Face credentials.

Two full 157-folder queue runs with `PYTHONHASHSEED` set to `71` and `83` produced byte-identical JSON with the same input paths and rule catalog. Replaying the snapshot label scorer also reproduced the committed evaluation JSON byte for byte. [Evaluation receipt](../frontend/src/benchmark-data.json)

Run `python scripts/update_readme_metrics.py` after refreshing the measurement receipts. GitHub Actions checks the table against those inputs.

| Real filing | Facts | Cold p50 before | Cold p50 after | Cached p50 after |
| --- | ---: | ---: | ---: | ---: |
| NFiniTi FY 2023 | 178 | 126 ms | 41 ms | 6 ms |
| Lumen FY 2023 | 946 | 626 ms | 180 ms | 13 ms |
| American Electric Power FY 2021 | 14,166 | 8,592 ms | 1,831 ms | 118 ms |

Profiling the largest filing pointed to individual DuckDB inserts. Fact registration now inserts bounded batches inside the same transaction and serializes a shared context once. Each latency profile uses ten sequential request pairs per version against initialized local stores. Uploads preserve the original bundle fingerprint, and cached results preserve the findings and calculation checks. [Timing receipts and workload hashes](measurements/representative-api-m3.json)

```bash
python scripts/benchmark_api.py --iterations 10 \
  data/herculean/auditing_env/XBRL/10k-aoix-20231031 \
  data/herculean/auditing_env/XBRL/10k-lumn-20231231 \
  data/herculean/auditing_env/XBRL/10k-aep-20211231
```

## Balance identity controls

For eight fixed annual reports, SEC Company Facts returned equal current-year USD amounts for `Assets` and `LiabilitiesAndStockholdersEquity`. Each original extracted instance confirmed those totals in one consolidated context. The rule stayed quiet on all eight observations and flagged all eight paired tests after a deliberate $10 million increase to the selected assets fact and its duplicates. Other rules and periods are outside this result. [Accession, context, and source receipts](measurements/sec-balance-controls.json) · [SEC Company Facts](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)

Run `python scripts/check_balance_controls.py` with `HERCULEAN_SEC_USER_AGENT` set to a project name and contact email.

## Interpretation

The dataset card reports 158 filings and 4,959 assertions. The pinned download contains 157 folders and 362 assertion rows. The snapshot scorer matches reported facts with observed labels. Precision and false-positive rate require independent negative cases. [Herculean dataset card](https://huggingface.co/datasets/TheFinAI/Herculean) · [Snapshot comparison](benchmark-replay.md)

The DQC preview covers three balance identities and three reporting-date cases derived from the 2023 sources. The optional 0015 check uses a locally fetched, hash-pinned US-GAAP 2023 catalog with 6,390 concept IDs and runs only for eligible undimensioned periodic-report facts. The scope excludes dimension-specific rules and exceptions that require broader taxonomy processing. [XBRL US DQC v31.0.6 source](https://github.com/DataQualityCommittee/dqc_us_rules/tree/v31.0.6)

## Expected failure modes

- **Unavailable contributor.** An unresolved company extension, missing tagged child, incompatible unit or conflicting duplicate produces a skip. Treat the skip count as coverage evidence.
- **Semantic tagging mistake.** A tag can have a compatible unit and still describe the wrong economic concept. Calculation replay may pass while the label is wrong.
- **Label granularity mismatch.** A CSV concept name with no context can match multiple observations. The scorer preserves multiplicity and reports which rows remain unmatched.
- **Explanation unavailable.** Provider errors and unverified selections produce the template. The dataset-scale faithfulness and citation rates remain pending.
