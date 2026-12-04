# Herculean Audit

Herculean checks the financial facts that software reads from SEC filings. It replays XBRL calculation links, accounts for rounding, and returns the original facts and XML lines behind each mismatch. A data team can run it before publishing a filing batch to an API or warehouse.

[Open the live SEC case](https://iferdous.github.io/Herculean/?case=10k-aoix-20231031) · [Benchmarks](#benchmarks) · [Run a batch review](#run-a-batch-review)

## A cash outflow became an inflow

NFiniTi’s FY 2023 filing reports **$17,507 used in operations**. The machine-readable calculation link weights the already negative net loss of **−$17,663** by **−1**. Add **$156** for accounts payable and the linkbase produces **+$17,819**.

NFiniTi inc. was formerly American Oil and Gas Inc. Its FY 2023 10-K is filed under CIK `1544400` as `aoix_10k.htm` on EDGAR and stored as `10k-aoix-20231031` in the benchmark. [SEC filing and name history](https://www.sec.gov/Archives/edgar/data/1544400/000147793224000456/aoix_10k.htm)

Herculean traced the **$35,326 gap** to those two inputs. A downstream system recomputing that subtotal would reverse the direction of cash flow. A fresh EDGAR import reproduced the finding and matched the benchmark bundle hash. [Original SEC filing](https://www.sec.gov/Archives/edgar/data/1544400/000147793224000456/aoix_10k.htm) · [Live import receipt](docs/measurements/edgar-nfiniti.json)

[![The live NFiniTi audit comparing reported and recomputed operating cash flow, with weighted inputs and source lines](docs/benchmark-audit.png)](https://iferdous.github.io/Herculean/?case=10k-aoix-20231031)

## Benchmarks

<!-- measurement-table:start -->

| Evidence | Measured result | Scope |
| --- | --- | --- |
| Fact extraction | **210,075 exact matches** | Compared duplicate-preserving fact records with Arelle in 157 filing folders. |
| DQC label recovery | **81 of 110 calculation labels** reproduced the same child sum | 28 skipped and 1 lacked a matching calculation. |
| Stock-class cross-check | **16 of 65 stock-class labels** reproduced the same member sum | 136 dimensional labels in the pinned snapshot. [Preview scope](docs/benchmark-replay.md#what-the-engine-recovered). |
| [Calculation coverage](docs/benchmark-replay.md#why-calculations-skip) | **18,000 skipped** (60.75% of checks) | First blocker for each skip, plus a seeded manual review of failed checks. |
| Known-good balance controls | **8 passed, 8 paired discrepancies detected** | One consolidated year-end identity per filing, checked against SEC Company Facts. |
| EDGAR outside the benchmark | **0 clear, 0 review, 10 inconclusive** | 10 fixed 10-Ks. 0 invalid. |
| Local API timing | **8.59 s → 1.83 s** cold upload p50 | 14,166-fact filing, 10 samples per path and version on an Apple M3. |

<!-- measurement-table:end -->

The label benchmark measures recovery on a pre-flagged cohort. The pinned download supplied **362 assertions**. The dataset card lists **4,959**. Benchmark-wide precision and false-positive rates remain unmeasured. [Pinned corpus and misses](docs/benchmark-replay.md) · [Receipts and reproduction](docs/validation.md) · [CI](https://github.com/iferdous/Herculean/actions/workflows/ci.yml)

The parser accepts extracted XBRL instances such as `*_htm.xml` and their local taxonomy files. EDGAR imports fetch the extracted instance. Direct inline XBRL intake from a filing’s `.htm` is a next stage. [Parser scope](docs/architecture.md#boundaries)

Individual checks pass on real filings. The 10 EDGAR filings outside the benchmark produced **1,891 passing calculations** and zero findings. All 10 stayed **inconclusive** because coverage was incomplete. The stock-class check moved two pre-flagged filings to review, bringing that cohort to **122 review**, **35 inconclusive**, and zero clear or invalid. The queue’s `clear` path is verified on a controlled fixture. [EDGAR receipt](docs/measurements/edgar-queue-sample.json) · [Queue comparison](docs/measurements/stock-class-preview.json) · [Clear-case regression](tests/test_review_queue.py)

The original Apple and Microsoft 10-Ks each show a passing assets calculation next to a skipped liabilities-and-equity calculation. Both linkbases refer to a commitments fact with no usable amount. [Apple trace](https://iferdous.github.io/Herculean/?case=0000320193-23-000106) · [Microsoft trace](https://iferdous.github.io/Herculean/?case=0000950170-23-035122) · [Case receipts](frontend/src/demo-data.json)

## Run a batch review

From a fresh clone, use Python 3.11 or later. The included fixture runs without a dataset login or model key.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
herculean-review tests/fixtures/synthetic/balance --output data/review/queue.json
```

The sample writes a **$4,000 mismatch** and exits **1**. Replace the fixture path with one or more extracted XBRL filing directories. The queue records the bundle hash, rule versions, checks, and source evidence. A pipeline can continue its other release checks on exit **0**, hold findings or incomplete checks on **1**, and route invalid files back to intake on **2**. [Queue contract](docs/review-queue.md)

A different failure shows why a passing sum can still need human review. RTB Digital amended its June 2026 10-Q after the machine-readable filing tagged a **$15 million** disclosure as **shares**. The reviewed-disclosure replay sends the original to review and matches the amendment. [Amended filing](https://www.sec.gov/Archives/edgar/data/1419275/000118518526004069/rtb10qa1063026.htm) · [Run the before-and-after replay](docs/public-use-cases.md)

## How it works

1. **Match comparable facts.** Resolve the concept, entity, period, dimensions, and unit before pulling inputs into a sum.
2. **Replay the calculation.** Apply each link’s signed weight and propagate the rounding interval. Disjoint intervals produce a finding. Missing or ambiguous inputs produce a coverage skip.
3. **Keep the evidence.** DuckDB stores original inputs and versioned audit records. FastAPI serves the trace, and the batch CLI makes it usable in a publishing job. [Architecture](docs/architecture.md)

<details>
<summary>Run the local browser or import from EDGAR</summary>

Install the Python package first. With Node 22.12 or later, start Vite and the local API in separate terminals.

```bash
npm --prefix frontend ci
npm --prefix frontend run dev
```

```bash
python scripts/seed_demo.py
python -m uvicorn herculean_audit.api.app:app --host 127.0.0.1 --port 8000
```

Open the local workspace to upload an extracted XML instance or flat XBRL ZIP. To import NFiniTi directly from EDGAR, set `HERCULEAN_SEC_USER_AGENT` to your project name and real contact email. Run the import with the API stopped, then restart the API and open the stored filing.

```bash
python scripts/ingest_edgar.py 1544400 10-K 2023-10-31
```

Run `python scripts/seed_demo.py --edgar` with the same SEC user agent to import the original Apple and Microsoft demo filings locally.

[Local API documentation](http://127.0.0.1:8000/docs) · [Optional explanation provider](docs/paid-explainer.md)

The [environment example](.env.example) lists the local settings. Export the settings you need before starting the API or running an EDGAR import.

</details>

<details>
<summary>Run the tests and reproduce the pinned benchmark</summary>

```bash
python -m pip install -r requirements-dev.txt -r requirements-benchmark.txt
ruff check .
pytest -q
python scripts/compare_arelle.py tests/fixtures/synthetic/balance --strict
npm --prefix frontend test
npm --prefix frontend run build
```

With Hugging Face dataset access approved, authorize the local CLI before downloading. Gated inputs and individual audit reports stay under the gitignored `data/` directory.

```bash
hf auth login
python scripts/download_benchmark.py
python scripts/fetch_dqc_catalog.py
export HERCULEAN_SIGN_CATALOG=data/rules/dqc-us-0015-usgaap-2023.csv
python scripts/evaluate_snapshot.py
```

[Full parser and Arelle reproduction](docs/benchmark-replay.md) · [Benchmark dataset and attribution](https://huggingface.co/datasets/TheFinAI/Herculean)

</details>

Engine version `0.1.0`. [Changelog](CHANGELOG.md) · [Scope and known limits](docs/validation.md) · [Interview walkthrough](docs/recruiter-walkthrough.md)

Licensed under the [MIT License](LICENSE).
