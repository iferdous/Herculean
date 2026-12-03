# Validation and open gates

| Stage | Verified here | Open dependency |
| --- | --- | --- |
| 0 · Setup | Local Python environment, fixture inventory, budget reservations and public Git history | Authorized corpus download and GitHub Actions workflow-write permission |
| 1 · Parser | Exact values, contextual joins, linkbase relationships and 3/3 Arelle records on one synthetic fixture | Full corpus parity, timings and coverage |
| 2 · Rules | Calculation replay, selected DQC 0004/0005 checks, optional scoped 0015 catalog, and exact-match scorer | Inspect actual labels, reconcile keys, and measure agreement |
| 3 · Storage | Repeated and failed runs, cache persistence, idempotent loading and amendments | Terminal SEC archive access and a successful live full-bundle ingest |
| 4 · API | Structured errors, upload bounds, persistent cache and local timing harness | Representative filing latency and load |
| 5 · Explanations | XML pointer checks, mocked selection, budget refusal and template fallback | Live paid provider run and a labelled explanation set |
| 6 · Demo | Desktop and mobile browser checks, synthetic mismatch, Apple and Microsoft replays | Original filing cases and a populated corpus scoreboard |
| 7 · Preview | Documented demo and verification commands | Benchmark-backed release evidence and multi-platform CI |

## Interpretation

The dataset card reports 158 filing folders and 4,959 assertions. These are published coverage figures. The repository scorer requires an explicit key derived from the available files and reports overlap with observed labels. It reports a flag rate on unlabelled filings and leaves verified negative cases unmeasured until a negative set exists. [Herculean dataset card](https://huggingface.co/datasets/TheFinAI/Herculean)

The DQC preview covers three balance identities and three reporting-date cases derived from the 2023 sources. The optional 0015 check uses a locally fetched, hash-pinned US-GAAP 2023 catalog with 6,390 concept IDs and runs only for eligible undimensioned periodic-report facts. The scope excludes dimension-specific rules and exceptions that require broader taxonomy processing. [XBRL US DQC v31.0.6 source](https://github.com/DataQualityCommittee/dqc_us_rules/tree/v31.0.6)

## Expected failure modes

- **Unavailable contributor.** An unresolved company extension, missing tagged child, incompatible unit or conflicting duplicate produces a skip. Treat the skip count as coverage evidence.
- **Semantic tagging mistake.** A tag can have a compatible unit and still describe the wrong economic concept. Calculation replay may pass while the label is wrong.
- **Label granularity mismatch.** A CSV concept name with no context can match multiple observations. The scorer preserves multiplicity and reports which rows remain unmatched.
- **Explanation unavailable.** Provider errors and unverified selections produce the template. The dataset-scale faithfulness and citation rates remain pending.
