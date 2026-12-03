# Herculean Audit

Trace an SEC filing total back to the tagged facts that should add up to it. Herculean Audit is a Python project for checking calculation consistency in XBRL filings and producing reproducible evidence for review.

## Development

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pip install --no-deps -e .
pytest -q
```

The development machine runs Python 3.13.7 on Apple Silicon. DuckDB and the development-only Arelle reference implementation are pinned in the requirements files.

## Benchmark access

Request access on Hugging Face and keep authorized downloads in `data/herculean/`. The inventory command prints the CSV's local schema so the rule and filing columns can be selected explicitly.

```bash
python scripts/inventory_ground_truth.py
```

The [Herculean dataset card](https://huggingface.co/datasets/TheFinAI/Herculean) describes the corpus and its CC BY 4.0 terms. Cite [Peng et al., Herculean: An Agentic Benchmark for Financial Intelligence](https://arxiv.org/abs/2605.14355) when using the dataset. The current checkout has no authorized corpus. Benchmark accuracy is pending.

## Scope

The project checks selected data-quality conditions for reporting and pipeline review. Any future model-generated explanation describes deterministic evidence. The tool provides no investment guidance, trading signals, or forecasts.
