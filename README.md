# Herculean Audit

Herculean checks the **machine-readable facts in SEC filings** before a reviewer or data pipeline relies on them. Give it extracted XBRL and its calculation linkbases. It recomputes supported totals, checks reporting contexts and units, and returns the facts and XML lines behind each decision.

[Open the live demo](https://iferdous.github.io/Herculean/?case=10k-aoix-20231031) · [Replay a filing correction](#replay-rtb-digitals-15-million-correction) · [Audit a batch](#put-a-batch-through-review) · [Measured results](#what-has-been-measured)

## Why build this?

In its June 2026 quarterly report, RTB Digital disclosed a **$15 million** cap on a price protection feature. A person reading the note saw a dollar amount. An application reading the tag saw a share-based concept and a shares unit. RTB filed an amendment to correct the tag. A pipeline that trusts only the tagged value can carry the wrong unit into every downstream table. [Original 10-Q](https://www.sec.gov/Archives/edgar/data/1419275/000118518526003545/rtb10q063026.htm) · [Amendment and explanation](https://www.sec.gov/Archives/edgar/data/1419275/000118518526004069/rtb10qa1063026.htm)

| Who uses it | What they can do today |
| --- | --- |
| Financial reporting reviewer | Compare a selected fact with a reviewed amount, unit, and reporting date. Inspect the source line before clearing a discrepancy. |
| Financial data engineer | Run every filing bundle through a batch gate. Keep the JSON review queue, and hold inputs with findings, incomplete coverage, or parse errors. |
| Analyst maintaining a financial history | Preserve separate EDGAR accessions for the original and amended filings. Recheck a changed figure before replacing the published observation. |

## Inspect a real cash-flow finding

NFiniTi’s FY 2023 filing reports **$17,507 used** in operating activities. Its calculation linkbase flips the sign of the tagged **−$17,663** net loss. After adding **$156** for accounts payable, the linkbase implies **+$17,819**. Herculean flags the **$35,326** gap and shows both weights for review. For a pipeline that recomputes subtotals, this changes a cash outflow into an inflow. [Original SEC filing](https://www.sec.gov/Archives/edgar/data/1544400/000147793224000456/aoix_10k.htm)

![The NFiniTi cash-flow audit showing a negative reported total, a positive computed total, and the two weighted inputs](docs/benchmark-audit.png)

Open the saved trace to inspect the current and prior reporting periods. To replay it yourself, audit the downloaded folder `10k-aoix-20231031` or import the filing from EDGAR using the steps below. [Open the NFiniTi demo](https://iferdous.github.io/Herculean/?case=10k-aoix-20231031) · [Case arithmetic and exact replay](docs/benchmark-replay.md#follow-the-nfiniti-sign-discrepancy)

## Replay RTB Digital’s $15 million correction

From the repository root, install the Python package and generate both small, source-backed XBRL fixtures. This takes Python 3.11 or later and no dataset login or model key.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
python scripts/replay_use_cases.py --fixtures data/use-case-replays
```

Check each observation against the reviewed disclosure. Both use the same numeric value and reporting date. The selected fact ID refers to the reconstructed fixture.

```bash
python scripts/check_disclosure.py data/use-case-replays/rtb-digital-1.xml \
  --fact-id reviewed-fact --value 15000000 --unit USD
python scripts/check_disclosure.py data/use-case-replays/rtb-digital-2.xml \
  --fact-id reviewed-fact --value 15000000 --unit USD
```

| Input | Observed value | Decision |
| --- | ---: | --- |
| Original 10-Q replay | 15,000,000 shares | `review`, exit 1. Inspect the tagged unit on XML line 13. |
| Amended 10-Q/A replay | 15,000,000 USD | `matched`, exit 0. The reviewed amount and unit agree. |

Here the expectation comes from a reviewer who read the note, and the two observations are reconstructions of a documented correction. For pre-filing use, substitute your extracted instance, actual fact ID, and approved expectation. The other replays exercise a **1,000-fold share-count error** documented by SEC staff and a deliberate prior-year mutation of Apple's **$29.965 billion** cash balance. [Sources, assumptions, and replay results](docs/public-use-cases.md)

## Put a batch through review

Pass one or more folders containing an extracted `*_htm.xml` instance and the related taxonomy and linkbases. A real reporting or ingestion job can run the same command before publishing its output.

```bash
herculean-review tests/fixtures/synthetic/balance --output data/review/queue.json
```

The sample exits **1** and writes a queue entry with a **$4,000** finding, the filing bundle’s SHA-256, the rule version, and the contributing values. Inspect `filings[].findings` for the rule result and `filings[].calculation_exceptions` for the weights and reported interval.

| Queue status | Meaning | Action |
| --- | --- | --- |
| `clear` | Configured checks ran and produced no findings or coverage issues | Continue the rest of your release checks. |
| `review` | At least one rule or calculation needs investigation | Open the source evidence and resolve or record the finding. |
| `inconclusive` | The available data or coverage did not support a complete check | Obtain the missing linkbase or resolve skips before clearing the input. |
| `invalid` | The filing bundle could not be loaded | Correct or replace the input folder. |

The command writes a record for every input before it exits. Use exit **0** when all entries are clear for these checks, **1** to hold the batch for review, and **2** to signal an invalid input. [Review queue contract](docs/review-queue.md)

## Follow a finding back to the filing

![A calculation finding with reported assets, expected assets, tolerance, and source XML evidence](docs/demo-audit.png)

The included synthetic finding checks assets of **$1,234,000** against **$800,000** of liabilities and **$430,000** of equity. All three facts were rounded to thousands.

1. **Resolve the inputs.** Match concept, entity, period, dimensions, and canonical unit. The calculation linkbase supplies the child relationships and their signed weights.
2. **Propagate rounding.** The children allow a sum from **$1,229,000 to $1,231,000**. The reported assets allow **$1,233,500 to $1,234,500**.
3. **Return the evidence.** The intervals do not overlap. The **$4,000** difference exceeds the combined **$1,500** tolerance. A missing or ambiguous contribution instead yields a coverage skip.

The same engine powers the Python CLI, the DuckDB-backed API, and the React review interface. The finding is deterministic. The optional explainer can select a review focus from existing evidence under a spend cap. [Architecture and calculation rules](docs/architecture.md)

<details>
<summary>Open the browser interface or import an EDGAR filing</summary>

The public demo serves saved cases. To audit your own filing in the browser, open the local workspace with Node 22.12 or later.

```bash
npm --prefix frontend ci
npm --prefix frontend run dev
```

Start the live API in another terminal with the Python environment active, then use **Audit** to upload an extracted instance or flat XBRL ZIP.

```bash
python scripts/seed_demo.py
python -m uvicorn herculean_audit.api.app:app --host 127.0.0.1 --port 8000
```

Set `HERCULEAN_SEC_USER_AGENT` to your project name and real contact email. With the API stopped, import NFiniTi’s FY 2023 submission into the local DuckDB file. Run the import again to verify it reuses the existing accession. Start the API and select the imported filing to rerun the audit.

```bash
python scripts/ingest_edgar.py 1544400 10-K 2023-10-31
```

[API reference on localhost](http://127.0.0.1:8000/docs) · [Paid explainer configuration](docs/paid-explainer.md)

</details>

## What has been measured?

<!-- measurement-table:start -->

| Evidence | Measured result | Scope |
| --- | --- | --- |
| Public disclosure replays | **3 discrepancies detected, 3 controls matched** | Source-backed reconstructions for RTB unit, SEC example scale, and Apple period. |
| Original SEC filings | **157 of 157 folders parsed**, 210,075 facts | The pinned snapshot includes 2 legacy XML instances. |
| Independent fact comparison | **210,075 records matched Arelle** | Exact tagged fact records across 157 filing folders. |
| DQC label recovery | **81 of 110 calculation labels** reproduced the same child sum | 28 skipped and 1 lacked a matching calculation. |
| Batch review | **120 review, 37 inconclusive, 0 invalid** | All downloaded folders in a pre-flagged cohort. |
| Known-good balance controls | **8 passed, 8 paired discrepancies detected** | One consolidated year-end identity per filing, checked against SEC Company Facts. |
| Local API timing | **8.59 s → 1.83 s** cold upload p50 | 14,166-fact filing, 10 samples per path and version on an Apple M3. |

<!-- measurement-table:end -->

The downloaded snapshot contains **362 assertions**, compared with **4,959** on the dataset card. The scoped negative-value check recovered **13 of 13** eligible labels out of 116. The balance controls apply to one rule and one reporting context per filing. Benchmark-wide precision, false-positive rates, and dimensional coverage remain open. [Benchmark scope and misses](docs/benchmark-replay.md) · [Balance-control receipts](docs/measurements/sec-balance-controls.json) · [Latency receipts](docs/measurements/representative-api-m3.json)

<details>
<summary>Run the tests and the authorized benchmark</summary>

```bash
python -m pip install -r requirements-dev.txt -r requirements-benchmark.txt
ruff check .
ruff format --check .
pytest -q
python scripts/compare_arelle.py tests/fixtures/synthetic/balance --strict
npm --prefix frontend test
npm --prefix frontend run build
```

With the seeded API, Vite, and Chrome running, `npm --prefix frontend run smoke` exercises desktop and mobile.

For corpus evaluation, approve access on Hugging Face and authorize the local CLI. Downloads and individual reports stay in the gitignored `data/` directory.

```bash
hf auth login
python scripts/download_benchmark.py
python scripts/inventory_ground_truth.py
python scripts/benchmark_parser.py data/herculean/auditing_env/XBRL
python scripts/fetch_dqc_catalog.py
export HERCULEAN_SIGN_CATALOG=data/rules/dqc-us-0015-usgaap-2023.csv
python scripts/evaluate_snapshot.py
```

The optional 2023 negative-value rule uses a checksum-verified published catalog. Run `python scripts/fetch_dqc_catalog.py` and set `HERCULEAN_SIGN_CATALOG=data/rules/dqc-us-0015-usgaap-2023.csv` to enable it.

</details>

Herculean is a filing QA preview for extracted XBRL and selected checks. A reviewer still needs to reconcile the filing with its source disclosure and applicable reporting requirements. [Release scope and known limits](docs/validation.md) · [Interview walkthrough and evidence-backed portfolio bullets](docs/recruiter-walkthrough.md)
