# Herculean Audit

A deterministic XBRL review tool that traces a reported SEC filing total to the facts, weights, and rounding bounds behind it.

The starter case flags a synthetic **$4,000** discrepancy. Opening the calculation shows exactly how the engine reached the result. Two additional cases replay published balance-sheet figures from Apple and Microsoft. The [recruiter walkthrough](docs/recruiter-walkthrough.md) connects those examples to real reporting and financial data workflows.

[View the live-run screenshot](docs/demo-audit.png) · [Validation and limitations](docs/validation.md)

## Run the demo

For a saved preview with no API or dataset credentials, use Node 22.12+.

```bash
npm --prefix frontend ci
npm --prefix frontend run dev
```

Open the local URL printed by Vite. For live auditing and uploads, start the API from the repo root in a second terminal with Python 3.11+.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
export PYTHONPATH=src
python scripts/seed_demo.py
python -m uvicorn herculean_audit.api.app:app --host 127.0.0.1 --port 8000
```

The live demo accepts an extracted XBRL instance or a flat ZIP containing one `*_htm.xml` instance and the matching schema and linkbases. Uploads stay in the local DuckDB store. The API is documented at [localhost:8000/docs](http://127.0.0.1:8000/docs).

## Run an audit from the terminal

```bash
PYTHONPATH=src python scripts/audit_filing.py --filing tests/fixtures/synthetic/balance --rules
```

For live EDGAR ingest, set `HERCULEAN_SEC_USER_AGENT` to your project name and real contact email. The client paces requests to at most five per second within one process.

```bash
PYTHONPATH=src python scripts/ingest_edgar.py 320193 10-K 2023-09-30
```

An optional configuration enables the scoped negative-value check using a verified DQC release. The catalog stays under gitignored `data/`.

```bash
PYTHONPATH=src python scripts/fetch_dqc_catalog.py
export HERCULEAN_SIGN_CATALOG=data/rules/dqc-us-0015-usgaap-2023.csv
```

## Validation

```bash
ruff check .
ruff format --check .
pytest -q --cov=herculean_audit.xbrl --cov=herculean_audit.calcgraph --cov=herculean_audit.rules
PYTHONPATH=src python scripts/compare_arelle.py tests/fixtures/synthetic/balance
npm --prefix frontend test
npm --prefix frontend run build
# With the seeded API and Vite dev server running, and Chrome installed
npm --prefix frontend run smoke
```

Arelle matched **3 of 3** fact records in the synthetic filing. The public replay examples each passed one balance-sheet check. These are fixture results. See the [validation record](docs/validation.md) for what remains unmeasured.

## Benchmark access

Complete the [Hugging Face access form](https://huggingface.co/datasets/TheFinAI/Herculean) in your own account. The helper downloads the pinned audit portion into gitignored `data/herculean/` and records a manifest. Use a read-only token with access to that dataset in `hf auth login`. The token stays in the local credential store.

```bash
python -m pip install -r requirements-benchmark.txt
hf auth login
PYTHONPATH=src python scripts/download_benchmark.py
PYTHONPATH=src python scripts/inventory_ground_truth.py
PYTHONPATH=src python scripts/benchmark_parser.py data/herculean/auditing_env/XBRL
PYTHONPATH=src python scripts/run_eval.py --help
```

The evaluation remains pending until the authorized snapshot is available and its labels are reconciled. The dataset is CC BY 4.0. Cite the paper when using it. [Herculean dataset card](https://huggingface.co/datasets/TheFinAI/Herculean), [Peng et al.](https://arxiv.org/abs/2605.14355)

## Architecture and scope

The [architecture notes](docs/architecture.md) describe how parsed evidence flows from the calculation graph and rules into DuckDB, FastAPI, and React. Local deterministic audits cost $0 in provider calls. An optional provider can select a review focus under a $20 default ledger cap and $0.10 per-request maximum. It is disabled by default.

This preview supports extracted XBRL, selected data-quality checks, and traceable review evidence. It provides no investment guidance, trading signals, or forecasts.
