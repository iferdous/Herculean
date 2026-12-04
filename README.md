# Herculean Audit

[![CI](https://github.com/iferdous/Herculean/actions/workflows/ci.yml/badge.svg)](https://github.com/iferdous/Herculean/actions/workflows/ci.yml)
[![Pages](https://github.com/iferdous/Herculean/actions/workflows/pages.yml/badge.svg)](https://github.com/iferdous/Herculean/actions/workflows/pages.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](pyproject.toml)
[![MIT License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![157 filing folders parsed](https://img.shields.io/badge/filings-157%20parsed-brightgreen)](docs/measurements/herculean-parser-m3.json)
[![210075 of 210075 Arelle facts matched](https://img.shields.io/badge/arelle-210075%2F210075-brightgreen)](docs/measurements/arelle-corpus.json)

> Checks the facts software reads from SEC filings by recomputing supported totals,
> flagging discrepancies, and tracing them to the original XML.

[![Live Demo — Open NFiniTi Finding](https://img.shields.io/badge/Live_Demo-Open_NFiniTi_Finding-205747?style=for-the-badge)](https://iferdous.github.io/Herculean/?case=10k-aoix-20231031)

[30-second demo script + four design decisions →](docs/recruiter-walkthrough.md)

![NFiniTi cash-flow walkthrough showing the sign reversal, signed inputs, and source XML](docs/demo-nfiniti.gif)

*NFiniTi FY 2023 reported **−$17,507**. The linked calculation produces **+$17,819**, a **$35,326 gap**
at **$1.50** rounding tolerance.*
[Download the narrated walkthrough (MP4)](docs/demo-nfiniti.mp4?raw=true) ·
[Filing receipt](docs/measurements/edgar-nfiniti.json)

## What it does — in 30 seconds

- **Recomputes totals** with Decimal rounding intervals, using tagged values and signed calculation links.
- **Checks selected data-quality rules** for balances (DQC 0004), dates (0005), negative values (0015),
  and flat stock-class totals (0117). [Rule coverage](docs/benchmark-replay.md#what-the-engine-recovered)
- **Shows the evidence** behind each calculation mismatch, including reported and computed amounts,
  rounding tolerance, contributor weights, and XML lines. [Evidence walkthrough](docs/recruiter-walkthrough.md)

## The findings that prove it

| Finding | What happened | Why it matters |
| --- | --- | --- |
| **NFiniTi FY 2023** · [SEC 10-K][nfiniti-sec] · [live trace][nfiniti-live] | A **−1** weight flips a **−$17,663** net loss. Add **$156** in accounts payable and **−$17,507** becomes **+$17,819**. [Audit receipt][nfiniti-receipt] | A pipeline that trusts the recomputation can publish an inflow where the filing reports an outflow. |
| **RTB Digital, June 2026** · [original 10-Q][rtb-original] · [amendment][rtb-amended] | The original tagged a **$15M** price-protection cap as shares. The amendment changed the tag and unit to USD. | A data feed can carry the wrong unit downstream even when the amount in the published note is correct. |

NFiniTi inc., formerly American Oil and Gas Inc., filed under CIK `1544400`. EDGAR serves the filing as
`aoix_10k.htm`, and the benchmark folder is `10k-aoix-20231031`. A fresh EDGAR import reproduced the
line **851** finding and matched the benchmark bundle hash. [SEC filing and name history][nfiniti-sec] ·
[Live import receipt][nfiniti-receipt]

[nfiniti-live]: https://iferdous.github.io/Herculean/?case=10k-aoix-20231031
[nfiniti-sec]: https://www.sec.gov/Archives/edgar/data/1544400/000147793224000456/aoix_10k.htm
[nfiniti-receipt]: docs/measurements/edgar-nfiniti.json
[rtb-original]: https://www.sec.gov/Archives/edgar/data/1419275/000118518526003545/rtb10q063026.htm
[rtb-amended]: https://www.sec.gov/Archives/edgar/data/1419275/000118518526004069/rtb10qa1063026.htm

### Follow a finding back to the filing

<details>
<summary>Open the annotated synthetic balance fixture</summary>

The parent reports **$1,234,000** in assets. The linked children are **$800,000** in liabilities and
**$430,000** in equity. Their combined interval is **$1,229,000–$1,231,000**, and the parent interval is
**$1,233,500–$1,234,500**. The **$4,000 gap** exceeds the **$1,500** rounding tolerance.
[Fixture audit record](frontend/src/demo-data.json)

![Synthetic balance audit showing a $4,000 discrepancy, contributor weights, and XML lines](docs/demo-audit.png)

</details>

<a name="benchmarks"></a>

## What has been measured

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

*Scope: the pinned download contains **362 assertions**. The dataset card lists **4,959**.
Benchmark-wide precision and false-positive rates remain unmeasured.*
[Benchmark scope and misses](docs/benchmark-replay.md)

[Extraction receipt](docs/measurements/arelle-corpus.json) ·
[Balance-control receipts](docs/measurements/sec-balance-controls.json) ·
[Latency receipts](docs/measurements/representative-api-m3.json) ·
[Validation and reproduction](docs/validation.md) · [CI](https://github.com/iferdous/Herculean/actions/workflows/ci.yml)

| Additional result | What the measurement covers |
| --- | --- |
| **157 of 157** folders parsed. **44.9 ms** median and **160.1 ms** p95. | Includes two legacy XML instances. Timed after reading inputs into memory. [Parser receipt](docs/measurements/herculean-parser-m3.json) |
| **13 of 13** eligible sign labels recovered. | There were 116 sign labels. The scoped rule leaves 103 outside coverage. [Label receipt](frontend/src/benchmark-data.json) |
| **122 review, 35 inconclusive, 0 clear, 0 invalid** in the pinned queue. | Stock-class checks moved two filings to review from a baseline of 120 review and 37 inconclusive. [Queue comparison](docs/measurements/stock-class-preview.json) |
| **1,891 passing calculations** across the separate EDGAR sample. | All ten 10-Ks stayed inconclusive with zero findings. A controlled fixture exercises `clear`. [EDGAR receipt](docs/measurements/edgar-queue-sample.json) · [Clear-case regression](tests/test_review_queue.py) |
| **$10M** asset mutations in the paired controls. | Each test used one reported identity in the consolidated year-end context. [Mutation receipt](docs/measurements/sec-balance-controls.json) |

The original Apple and Microsoft 10-Ks each show a passing assets calculation alongside a skipped
liabilities-and-equity calculation. Both linkbases reference a commitments fact with an unusable amount.
[Apple trace](https://iferdous.github.io/Herculean/?case=0000320193-23-000106) ·
[Microsoft trace](https://iferdous.github.io/Herculean/?case=0000950170-23-035122) · [Case records](frontend/src/demo-data.json)

## How it works

```mermaid
flowchart LR
    A["SEC EDGAR or local XBRL bundle"] --> B["XBRL parser"]
    B --> C["Calculation graph"]
    C --> D["Deterministic rules"]
    D --> E["DuckDB evidence store"]
    E --> F["FastAPI"]
    F --> G["React review UI"]
    D --> I["Batch review queue"]
    D -.-> H["Optional model selects evidence"]
```

- **Parser** resolves the concept, entity, period, unit, and dimensions and fingerprints the source bundle.
  [XBRL code](src/herculean_audit/xbrl/)
- **Calculation graph** applies signed weights to Decimal intervals. Missing or ambiguous inputs produce a skip.
  [Calculation code](src/herculean_audit/calcgraph/)
- **Rule engine** runs CALC_SUM and scoped DQC checks, including the 0117 stock-class preview.
  [Rule code](src/herculean_audit/rules/) · [Measured scope](docs/benchmark-replay.md#what-the-engine-recovered)
- **Store and API** batch DuckDB writes, cache audits by fingerprint and rule version, and serve source evidence.
  The batch CLI writes a review queue from the same checks.
  [Store](src/herculean_audit/store/) · [API](src/herculean_audit/api/) · [Queue](src/herculean_audit/review/)
- **Optional explainer** selects evidence from completed checks under a **$0.10** per-filing cap.
  [Explainer code](src/herculean_audit/explainer/) · [Budget and test](docs/paid-explainer.md)

[Architecture and calculation rules](docs/architecture.md)

<a name="run-a-batch-review"></a>

## Try it yourself

The disclosure replay runs from a fresh clone with [Python 3.11+](pyproject.toml).
The checked-in examples supply the inputs.

```bash
python3 -m venv .venv && source .venv/bin/activate
python -m pip install .
python scripts/replay_use_cases.py --fixtures data/use-case-replays
```

<details>
<summary>Replay RTB Digital’s $15 million correction</summary>

```bash
PYTHONPATH=src python scripts/check_disclosure.py data/use-case-replays/rtb-digital-1.xml \
  --fact-id reviewed-fact --value 15000000 --unit USD
PYTHONPATH=src python scripts/check_disclosure.py data/use-case-replays/rtb-digital-2.xml \
  --fact-id reviewed-fact --value 15000000 --unit USD
```

| Input | Observed value | Decision |
| --- | --- | --- |
| [Original 10-Q][rtb-original] reconstruction | **15,000,000 shares**, XML line **13** | `review`, exit **1** |
| [Amended 10-Q/A][rtb-amended] reconstruction | **15,000,000 USD**, XML line **13** | `matched`, exit **0** |

The reviewer reads the note, selects the tagged fact, and supplies the expected USD unit.
The two XML observations are reconstructions. The replay also covers the SEC’s **1,000-fold** share-count error and
a deliberately changed reporting date on Apple’s **$29.965B** cash balance. All three discrepancies were flagged,
and all three paired controls matched. [Sources, assumptions, and replay results](docs/public-use-cases.md)

</details>

<details>
<summary>Put a batch through review</summary>

```bash
herculean-review tests/fixtures/synthetic/balance --output data/review/queue.json
```

The sample writes a **$4,000 mismatch** and exits **1**. Replace the fixture path with one or more extracted
XBRL filing directories. The queue records the bundle SHA-256, rule versions, contributing values, and source evidence.

| Status | Next action |
| --- | --- |
| `clear` | Continue the remaining publishing controls. |
| `review` | Hold and investigate the discrepancy. |
| `inconclusive` | Retrieve missing inputs or resolve incomplete coverage. |
| `invalid` | Send the input back to intake. |

Exit **0** when all inputs clear, **1** for review or incomplete coverage, and **2** if any bundle is invalid.
[Review queue contract](docs/review-queue.md) · [Synthetic audit record](frontend/src/demo-data.json)

</details>

<details>
<summary>Open the browser interface or import an EDGAR filing</summary>

After installing the Python package, start Vite and the local API in separate terminals.
Use Node 22.12 or later on the Node 22 line. [Frontend toolchain](frontend/package-lock.json)

```bash
npm --prefix frontend ci
npm --prefix frontend run dev
```

```bash
python scripts/seed_demo.py
python -m uvicorn herculean_audit.api.app:app --host 127.0.0.1 --port 8000
```

Upload an extracted XML instance or flat XBRL ZIP. For EDGAR, set `HERCULEAN_SEC_USER_AGENT` to your project
name and real contact email. Run the import with the API stopped, then restart the API and open the stored filing.
Run the import twice to verify accession reuse. [NFiniTi import receipt][nfiniti-receipt]

```bash
python scripts/ingest_edgar.py 1544400 10-K 2023-10-31
```

Run `python scripts/seed_demo.py --edgar` with the same user agent to import the Apple and Microsoft filings.
Export the settings you need before starting the API or running an EDGAR import.
[Local API documentation](http://127.0.0.1:8000/docs) · [Environment example](.env.example) ·
[Paid explainer configuration](docs/paid-explainer.md)

</details>

Herculean is a filing QA preview for extracted XBRL and selected checks. A reviewer still needs to reconcile
the filing with its source disclosure and applicable reporting requirements.
[Release scope and known limits](docs/validation.md) ·
[Interview walkthrough and evidence-backed portfolio bullets](docs/recruiter-walkthrough.md)

## What it doesn't do — yet

- **Accuracy across the benchmark remains open.** The calculation sweep recorded **11,061 passes**,
  **569 failures**, and **18,000 skips** (**60.75%**). The manual review covers a seeded sample of **20** failures.
  [Skip reasons and triage](docs/benchmark-replay.md#why-calculations-skip)
- **Dimensional checks cover flat stock classes.** The scoped 0117 preview reproduced **16 exact sums**
  across **65 eligible labels**. Multi-axis and nested tables remain open.
  [Dimensional scope](docs/benchmark-replay.md#what-the-engine-recovered)
- **Direct inline XBRL is the next parser stage.** Use extracted instances such as `*_htm.xml` and their
  local taxonomy files today. [Parser scope](docs/architecture.md#boundaries)
- **The API runs locally.** Hosted use needs authentication, a CORS policy, upload lifecycle controls,
  and pagination for large calculation trees. Pages serves saved evidence.
  [Hosting scope](docs/architecture.md#hosted-backend-work)
- **The rules decide.** The optional model selects evidence from deterministic findings.
  Live paid-provider evaluation remains open. [Explainer scope](docs/paid-explainer.md) · [Validation](docs/validation.md)

## Tech stack

| Layer | Technology |
| --- | --- |
| Language | [Python 3.11+](pyproject.toml) |
| API and storage | [FastAPI and DuckDB](requirements.txt) |
| Parser and calculations | [lxml](requirements.txt) and [Decimal intervals](src/herculean_audit/calcgraph/) |
| Frontend | [React 19, TypeScript, and Vite](frontend/package.json) |
| Reference parser | [Arelle 2.47.6](docs/measurements/arelle-corpus.json) |
| CI | [GitHub Actions on Linux, macOS Intel, and macOS ARM](.github/workflows/ci.yml) |
| Public demo | [GitHub Pages](.github/workflows/pages.yml) |

## Project structure

```text
src/herculean_audit/
  xbrl/       # Instance facts, taxonomy links, source bundles
  calcgraph/  # Calculation networks and Decimal intervals
  rules/      # CALC_SUM and scoped DQC 0004, 0005, 0015, 0117
  ingest/     # SEC EDGAR filing discovery and request pacing
  store/      # DuckDB, migrations, audit history
  api/        # FastAPI, uploads, source excerpts, rate limits
  eval/       # Pinned label replay and coverage analysis
  explainer/  # Evidence selection and budget ledger
  review/     # Batch review and exit status
frontend/     # React evidence workspace and benchmarks
scripts/      # Benchmark, ingest, and demo tooling
tests/        # Unit tests, synthetic fixtures, live EDGAR integration
docs/         # Validation, architecture, and measurement receipts
```

## Tests

```bash
python -m pip install -r requirements-dev.txt -r requirements-benchmark.txt
ruff check . && ruff format --check .
pytest -q
npm --prefix frontend test && npm --prefix frontend run build
```

The regular Python suite passed **69 tests**. The recorded full-package coverage baseline was **88.46%**
against an **87%** CI gate. The two live EDGAR cases run separately.
[CI run](https://github.com/iferdous/Herculean/actions/runs/47275122148) ·
[Coverage receipt](docs/measurements/full-package-coverage.json) · [Integration tests](docs/validation.md#local-measurements)

<details>
<summary>Run the reference check and reproduce the pinned benchmark</summary>

```bash
python scripts/compare_arelle.py tests/fixtures/synthetic/balance --strict
python scripts/update_readme_metrics.py --check
```

With Hugging Face dataset access approved, authorize the local CLI before downloading.
Gated inputs and individual audit reports stay under the gitignored `data/` directory.

```bash
hf auth login
python scripts/download_benchmark.py
python scripts/fetch_dqc_catalog.py
export HERCULEAN_SIGN_CATALOG=data/rules/dqc-us-0015-usgaap-2023.csv
python scripts/evaluate_snapshot.py
```

[Full parser and Arelle reproduction](docs/benchmark-replay.md) ·
[Benchmark dataset and attribution](https://huggingface.co/datasets/TheFinAI/Herculean)

</details>

Engine version `0.1.0`. [Changelog](CHANGELOG.md)

## For interviewers

[30-second demo script + four design decisions →](docs/recruiter-walkthrough.md)

## License

MIT. [License text](LICENSE)
