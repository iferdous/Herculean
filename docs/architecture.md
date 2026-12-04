# Architecture

```mermaid
flowchart LR
    A["Extracted instance + local linkbases"] --> B["XBRL parser"]
    B --> C["Canonical fact groups"]
    C --> D["Calculation networks and rules"]
    D --> E["Versioned report in DuckDB"]
    E --> F["FastAPI"]
    F --> G["React evidence and evaluation"]
    E --> H["Template and source pointers"]
    H --> F
    I["Opt-in model selection"] --> H
```

## Identity and arithmetic

A fact carries an expanded concept name, XML source line, report context, unit, value, and declared decimal accuracy. Context comparison includes entity, period, dimensions, and additional role content. Unit comparison includes expanded numerator and denominator measures. Equivalent local IDs can match. A different segment, currency, or period cannot fill a missing contribution.

Calculation arcs stay in their own extended role and summation arcrole. The replay multiplies each child interval by the edge weight, adds the resulting intervals, and intersects the result with the parent interval. Usable duplicate observations contribute their shared interval. Any unresolved endpoint, conflicting value, or cyclic parent leaves an explicit coverage record. The preview uses round-to-nearest intervals and requires all modelled contributors. [Calculations 1.1](https://www.xbrl.org/Specification/calculation-1.1/REC-2023-02-22/calculation-1.1-REC-2023-02-22.html)

The DQC 0117 stock-class preview uses local definition arcs, the statement role and the declared flat member list. It compares an undimensioned USD fact with same-period, same-entity member facts through the same interval arithmetic. Findings use the existing evidence fields and cite member XML lines. The calculation tree and its totals continue to report summation linkbase checks. The benchmark reports stock-class coverage separately. [Scope and measured outcomes](benchmark-replay.md#what-the-engine-recovered)

## Storage and invalidation

DuckDB keeps accession-derived filing records, raw source documents, duplicate-preserving facts, versioned results, and append-only attempts. Monetary values persisted as decimal strings retain the input precision beyond DuckDB's fixed-scale decimal limits. The original and amended accession can coexist. Imports that present the same identity with different content fail explicitly.

The cache key includes the hash of the entire source bundle, filing ID, engine version, and rule versions. A changed linkbase is a changed input even when the instance file is byte-identical. The optional DQC sign catalog hash is part of the rule version. Cached results still generate audit history events.

## Review

FastAPI runs blocking work outside the event loop. A local writer owns DuckDB, and the React workspace shows counts, evidence, coverage, and source URLs. The optional explainer selects from existing review focuses and source pointers under a durable spending reservation. The fixture demo and local audit need no provider key.

## Boundaries

The parser supports extracted XBRL instances and a local taxonomy subset. It leaves iXBRL transformation, full discoverable taxonomy validation, semantic correctness, and complete official DQC parity for later work. Missing benchmark labels cannot certify that a filing is clean.

A conversion probe against NFiniTi’s original inline filing loaded the base taxonomy offline. The numeric facts matched the SEC-extracted instance in the probe. The bundled converter reported unknown SEC transformations for filing metadata. Direct intake needs the SEC transformation registry and a parity test against the extracted instance before it can support the same audit guarantees, including tag values and source provenance. Until then, use EDGAR’s extracted instance with its local linkbases. [Original SEC filing](https://www.sec.gov/Archives/edgar/data/1544400/000147793224000456/aoix_10k.htm) · [Arelle SEC transformation plugin](https://github.com/arelle/arelle/blob/master/docs/source/plugins/popular/transforms_sec.md)

EDGAR selection uses CIK, form and period. A company can have no ticker, so the filing can still be registered and found by accession. The importer looks for the extracted-instance filename derived from the primary document stem. If it is absent, the error shows the expected filename and a limited manifest listing so the operator can locate the bundle.

## Hosted backend work

| Current behavior | Work needed for hosted use |
| --- | --- |
| The local API accepts requests without authentication. | Authenticate callers and enforce access per filing and audit run. |
| Vite proxies same-origin API calls in the local workspace. The static Pages build uses saved data and the API has no CORS policy. | Configure a backend URL and a specific origin allowlist if the public interface needs live data. |
| The local DuckDB store retains uploads and has no deletion endpoint. | Define retention and transactional deletion for raw documents, derived facts, audit results and associated metadata. |
| `/filings/{id}/calc-tree` returns every calculation in one response. | Introduce pagination with stable ordering and preserve the total coverage count. |
| `latest_report` sorts by creation time. Equal timestamps have no tie-break. | Order by creation time and a persisted version or sequence with well-defined precedence. |

## Known parser behaviours

**Duplicate context or unit IDs.** When multiple valid definitions share an ID, the index drops that ID to avoid choosing one definition. Every fact that references the ID loses the associated context or unit for matching. Review the duplicate definition and its dependants before interpreting the resulting skips.

**Accuracy bounds.** Decimal accuracy outside ±120, or precision at or below zero, produces an issue and leaves the observation unusable for numeric replay. The bounds keep interval arithmetic within the implementation’s supported precision.

**Typed dimension identity.** The parser uses a representation of the parsed child tree to key a `typedMember`. It preserves local structural distinctions. Comparing keys made by different XML processors or text normalization rules needs a separate equivalence check.

**Unknown context or unit.** The parser retains the tagged observation and records the missing reference. The fact count includes it. Calculation grouping requires known context and unit keys, so the observation cannot supply a contributor.

**Linkbase locator fallback.** Local schema IDs take precedence. For unresolved locators the parser can infer a namespace from the taxonomy family and filename. If two namespaces share a family string, that fallback can be ambiguous or pick a namespace whose concept differs from the intended one. Keep the local schemas and inspect unresolved locator notes when validating a finding.
