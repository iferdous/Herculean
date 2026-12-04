# Engineering decisions

## Stage 0

- Use Herculean Audit as the working name and the existing Apple Silicon Python 3.13.7 with a project virtual environment.
- Keep Arelle development-only so the engine has an independent reference processor.
- Treat the Hugging Face corpus as an integration dependency. Preserve the dataset card's counts as published metadata and derive any scored results from a local run.
- Use a local SQLite ledger to reserve the maximum possible charge atomically before a paid request. The default ceiling is $20. This stage has no provider calls.

## Local preview

- Use a React and Vite evidence workspace with a FastAPI proxy, plus saved audit snapshots for a no-backend preview.
- Reconstruct two labelled examples from published annual-report balance sheets. Run the same engine against them as the synthetic case and retain source links.
- Treat DQC rule results as scoped preview implementations. Reconcile corpus labels before offering accuracy figures.
- Use the full filing bundle SHA-256 for cache invalidation. Store monetary values as exact strings in DuckDB.
- Allow an opt-in provider to choose a review focus and a verified evidence pointer. Keep all amounts, verdicts and explanations within deterministic templates.
- Keep the CI workflow on a local branch while GitHub workflow-write access is unavailable.

## Public preview

- Push workflows over repository SSH and run the same Python and frontend checks on Linux and macOS. Linux also exercises live audit and upload through Chromium.
- Publish saved evidence and the evaluation scoreboard on GitHub Pages. The public build needs no backend or credentials. Ad hoc filings stay in the user's local store.
- Batch fact inserts inside the existing registration transaction. This reduces write overhead while preserving exact decimal strings, nullable fields, source lines, and accession identity.
- Cross-check consolidated totals against the SEC Company Facts endpoint for one rule. Use paired mutations to verify the rule fires in each selected context.
- Load pinned public taxonomy releases into Arelle offline. Treat a failed reference load as missing comparison coverage.
