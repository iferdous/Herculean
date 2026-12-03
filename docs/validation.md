# Validation and open gates

The second preview includes the authorized full-folder run. See [the pinned corpus replay](benchmark-replay.md) for its data manifest, label matching method, exact case, and remaining coverage gaps. The table below distinguishes the independent preview checks from open validation.

| Stage | Verified here | Open dependency |
| --- | --- | --- |
| 0 · Setup | Local Python environment, fixture inventory, budget reservations and public Git history | GitHub Actions workflow-write permission |
| 1 · Parser | 157/157 folders parsed, 210,075 facts and local timing | Full independent oracle parity |
| 2 · Rules | 81/110 calculation labels recovered with the same sum; 13/13 scoped sign labels recovered | Dimensional aggregation, wider sign coverage and negative controls |
| 3 · Storage | Repeatable local store and complete 157-folder review queue | Terminal SEC archive access for fresh remote imports |
| 4 · API | Structured errors, upload bounds, persistent cache and local timing harness | Representative filing latency and load |
| 5 · Explanations | XML pointer checks, mocked selection, budget refusal and template fallback | Live paid provider run and a labelled explanation set |
| 6 · Demo | Desktop and mobile browser checks, original NFiniTi filing and published corpus scoreboard | Hosted demo |
| 7 · Preview | Documented operator workflow, verified preview and benchmark evidence | Multi-platform CI |

## Local measurements

On an Apple M3 with Python 3.13.7, **61 tests passed** and the XBRL, calculation, and rule modules had **88.52% line coverage** on `main`. The suite includes 256 generated filing bundles that vary signed weights, rounding precision, and missing children. The frontend production build and desktop and mobile browser smoke checks passed.

A fresh GitHub clone of `v0.1.0-preview.2` installed through the README commands, reproduced the original and amended RTB decisions, and wrote the expected $4,000 finding to a batch queue. The source-backed fixtures run without Hugging Face credentials.

Two full 157-folder queue runs with `PYTHONHASHSEED` set to `71` and `83` produced byte-identical JSON with the same input paths and rule catalog. Replaying the snapshot label scorer also reproduced the committed evaluation JSON byte for byte. [Evaluation receipt](../frontend/src/benchmark-data.json)

| Synthetic API path | Runs | P50 | P95 |
| --- | ---: | ---: | ---: |
| New three-fact XBRL bundle | 30 | 17.912 ms | 22.322 ms |
| Cached replay | 30 | 5.450 ms | 7.644 ms |

The harness measured end-to-end local TestClient requests with DuckDB persistence. The results describe the three-fact synthetic input and include no remote SEC download or model calls. [Machine-readable measurement](measurements/synthetic-api-m3.json)

## Interpretation

The dataset card reports 158 filings and 4,959 assertions. The pinned download contains 157 folders and 362 assertion rows. The snapshot scorer matches reported facts with observed labels. Precision and false-positive rate require independent negative cases. [Herculean dataset card](https://huggingface.co/datasets/TheFinAI/Herculean) · [Snapshot comparison](benchmark-replay.md)

The DQC preview covers three balance identities and three reporting-date cases derived from the 2023 sources. The optional 0015 check uses a locally fetched, hash-pinned US-GAAP 2023 catalog with 6,390 concept IDs and runs only for eligible undimensioned periodic-report facts. The scope excludes dimension-specific rules and exceptions that require broader taxonomy processing. [XBRL US DQC v31.0.6 source](https://github.com/DataQualityCommittee/dqc_us_rules/tree/v31.0.6)

## Expected failure modes

- **Unavailable contributor.** An unresolved company extension, missing tagged child, incompatible unit or conflicting duplicate produces a skip. Treat the skip count as coverage evidence.
- **Semantic tagging mistake.** A tag can have a compatible unit and still describe the wrong economic concept. Calculation replay may pass while the label is wrong.
- **Label granularity mismatch.** A CSV concept name with no context can match multiple observations. The scorer preserves multiplicity and reports which rows remain unmatched.
- **Explanation unavailable.** Provider errors and unverified selections produce the template. The dataset-scale faithfulness and citation rates remain pending.
