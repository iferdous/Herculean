# Recruiter walkthrough

Herculean Audit is a filing data-quality tool. It recomputes tagged financial totals and shows a reviewer which facts, calculation weights, and rounding assumptions produced a finding. The engine can run offline and replay the same evidence from a versioned record.

## A 30-second demo

1. The public demo and the local workspace open on **NFiniTi · FY 2023**. The filing reports **$17,507 used** in operations. The linkbase implies **$17,819 generated**, a **$35,326** discrepancy in the structured calculation. [Open the saved audit](https://iferdous.github.io/Herculean/)
2. In **Trace the calculation**, point to the **−1** weight on the already negative net loss, the two source lines, and the reporting period. A reviewer can use that trace before publishing a recomputed figure.
3. To show the original tag, run the imported NFiniTi filing in the local workspace and open **Full finding details → Show XML excerpt**. The excerpt highlights line 851 and the signed reported value. [Local setup](../README.md#try-it-yourself) · [Original SEC filing](https://www.sec.gov/Archives/edgar/data/1544400/000147793224000456/aoix_10k.htm)
4. Open **Benchmarks**. The parser matched 210,075 Arelle fact records, and 81 of 110 known non-dimensional calculation labels reproduced the same sum. The separate receipts show what each test established. [Benchmark scope](benchmark-replay.md)

[Download the narrated walkthrough (MP4)](demo-nfiniti.mp4?raw=true)

## What this changes in a real workflow

**Reporting team.** A reviewer can investigate a suspicious cell before a structured filing goes out. The panel narrows the question to the reported total, the contributions, and their precision. A mismatch could originate in an underlying number, an incorrect tag, a unit, or a relationship. The evidence gives the reviewer a place to start.

**Data engineering team.** A downstream pipeline can quarantine flagged records before emitting a chart or financial data product. Context identity is essential. SEC staff have observed facts tagged with dates carried over from a prior-period filing. A valid-looking number can land in the wrong time series. [SEC staff observations on context dates](https://www.sec.gov/newsroom/whats-new/osd-announcement-011422-incorrect-context-dates)

**Amendment tracking.** RTB Digital filed a Form 10-Q/A to correct a $15 million value that appeared correctly in the human-readable note but was tagged as shares in the machine-readable filing. Original and amended records need separate accession IDs so downstream users can trace what changed. The reviewed-disclosure check now reproduces the mismatch in a reconstruction when the reviewer selects the fact and supplies the expected USD unit. [RTB Digital amendment disclosure](https://www.sec.gov/Archives/edgar/data/1419275/000118518526004069/rtb10qa1063026.htm)

## Passing and skipped checks on original filings

| Filing | Facts parsed | Total assets, reported and recomputed | Assets | Liabilities and equity |
| --- | ---: | ---: | --- | --- |
| Apple FY 2023 | 1,164 | $352.583B | Passed | Skipped |
| Microsoft FY 2023 | 1,839 | $411.976B | Passed | Skipped |

Both cases use the original EDGAR instance and calculation links. The assets check reproduces the exact sum. The liabilities-and-equity linkbase includes a commitments-and-contingencies fact with no usable amount, so the queue preserves the gap in coverage. A reviewer can accept the supported assets check and inspect that link separately. [Apple demo](https://iferdous.github.io/Herculean/?case=0000320193-23-000106) · [Microsoft demo](https://iferdous.github.io/Herculean/?case=0000950170-23-035122) · [Accession and calculation receipts](../frontend/src/demo-data.json)

## Portfolio copy

- Built a Python XBRL parser and deterministic calculation engine that read **210,075 tagged facts from 157** filing bundles in the pinned Herculean snapshot. The engine reproduced the exact child sum for **81 of 110** known non-dimensional calculation labels. [Parser receipt](measurements/herculean-parser-m3.json) · [Label receipt](../frontend/src/benchmark-data.json)
- Built a batch review queue that writes versioned JSON findings with filing hashes, source lines, and signed contributions. Running it across **157 pre-flagged filing bundles** routed **122** to review and **35** to incomplete-coverage triage. [Review contract](review-queue.md) · [Queue receipt](measurements/stock-class-preview.json)
- Cut median cold upload and audit time from **8.59 s to 1.83 s** for a **14,166-fact SEC filing** by batching DuckDB writes. Ten local request pairs per version verified that cached reports preserved the findings and calculation checks. [Timing receipt](measurements/representative-api-m3.json)

Four decisions worth being able to explain in an interview

- **Why Decimal?** Reported values and their uncertainty bounds have base-ten meaning. A floating-point approximation adds noise at the decision boundary.
- **Why context and unit?** A single concept can appear for different years, currencies, and business segments. Compare the wrong versions and correct numbers can produce a convincing false flag.
- **Why separate skips and failures?** Missing components leave a calculation underdetermined. A skip reports incomplete coverage. A failure means the available complete inputs disagree beyond rounding.
- **Why a constrained explainer?** A provider can choose which recorded evidence to emphasize. The audit and its citations remain reproducible without a model.

If the interviewer asks how a human-readable disclosure can disagree with its tag, open **Use cases → RTB Digital**. The original and amendment stay distinct, the amount stays 15 million, and the unit changes from shares to USD. [Public use cases](public-use-cases.md)
