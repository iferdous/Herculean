# Engineering decisions

## Stage 0

- Use Herculean Audit as the working name and the existing Apple Silicon Python 3.13.7 with a project virtual environment.
- Keep Arelle development-only so the engine has an independent reference processor.
- Treat the Hugging Face corpus as an integration dependency. Preserve the dataset card's counts as published metadata and derive any scored results from a local run.
- Use a local SQLite ledger to reserve the maximum possible charge atomically before a paid request. The default ceiling is $20. This stage has no provider calls.
