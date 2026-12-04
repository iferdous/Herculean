# Changelog

## 0.1.0

- Added a deterministic XBRL audit, EDGAR import, DuckDB evidence store, review queue, and a public React demo.
- Added original SEC evidence for NFiniTi, Apple, and Microsoft. The saved RTB disclosure cases reproduce the change from shares to USD in a reconstructed input.
- Replayed the pinned 157-folder download and matched 210,075 tagged facts against Arelle. Published label recovery for two calculation families, a scoped sign rule, and the manual review of 20 calculation failures.
- Measured local API timing, balance checks with paired mutations, and queue outcomes on 10 EDGAR filings outside the benchmark. Added a full-package CI coverage gate and opt-in EDGAR tests for two original filings.
- Open work includes direct inline XBRL intake, wider dimensional coverage, full taxonomy validation, and live paid-provider evaluation. [Validation and open gates](docs/validation.md)
