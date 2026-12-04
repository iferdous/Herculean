# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Who it serves

- **Financial data engineering.** A pipeline reads tagged financial statements and decides which records can move to its next publishing control.
- **Filing preparation.** A reviewer needs the subtotal, the contributing facts and the location of the original tag to investigate a discrepancy.
- **Evaluation and hiring.** A reviewer should be able to trace one finding immediately and reproduce the measured claims using the repository.

## Decision the product supports

Run Herculean on extracted XBRL bundles before publishing derived numbers.
The batch command assigns a decision to each filing and saves its evidence with the input fingerprint.
An operator can compare successive imports and distinguish a resubmitted bundle from an amended accession.

| Queue status | Operator action |
| --- | --- |
| Clear | Continue the remaining release controls. |
| Review | Compare the flagged fact, contributors and original disclosure. Record the resolution before publishing derived values. |
| Inconclusive | Inspect coverage notes and obtain the missing information. Preserve the reason when handing the filing off. |
| Invalid | Fix the intake package and rerun the audit. |

[Command, exit codes, and JSON evidence](docs/review-queue.md)

## Read the first finding

The NFiniTi FY 2023 case opens by default. Its reported operating cash flow is negative.
A calculation link applies a negative weight to an already negative net loss.
A consumer that trusts only the linkbase recomputation would publish an inflow.

Follow the signed inputs to their XML lines. Check the reporting period and the dollar rounding interval.
The audit demonstrates an inconsistency in the tagged calculation. The readout preserves the original reported number and the recomputation so the reviewer can decide how to route the record.

[Open the original filing trace](https://iferdous.github.io/Herculean/?case=10k-aoix-20231031) · [EDGAR replay receipt](docs/measurements/edgar-nfiniti.json)

## When the numbers add up

The original Apple and Microsoft cases show two checks per filing.
The assets calculation passes. A second calculation skips because a commitments-and-contingencies fact has no usable numeric amount.
A reviewer can distinguish supported arithmetic from incomplete coverage within the same filing.

[Apple balance-sheet trace](https://iferdous.github.io/Herculean/?case=0000320193-23-000106) · [Microsoft balance-sheet trace](https://iferdous.github.io/Herculean/?case=0000950170-23-035122)

## When the tag is wrong and the sum is right

RTB Digital's 10-Q amendment documents a price-protection cap tagged in shares instead of dollars.
The disclosure check asks the reviewer to select the fact and supply the known unit.
Its reconstructed original and amended cases reproduce the decisions without relying on a model to infer the accounting treatment.

Keep the original and amended accession IDs separately when replacing an extracted value downstream.
A passing arithmetic identity can coexist with a unit, date or scale problem.

[Original and amended disclosure replay](docs/public-use-cases.md)

## How a decision is made

1. Match expanded concept, entity, period, unit and dimensions.
2. Apply each calculation arc's weight and add the child intervals with Decimal arithmetic.
3. Intersect the recomputed interval with the reported interval. Send disjoint intervals to review.
4. Record missing or ambiguous contributors as skipped. Preserve the source bundle and rule versions used by the decision.

Scoped rule checks add evidence about balance identities, periods, signs and selected stock-class totals.
The optional paid explainer selects a citation from deterministic findings. The rule output stays the same.
The evidence view and batch queue use the same deterministic decisions.

[Implementation and storage](docs/architecture.md) · [Explanation budget](docs/paid-explainer.md)

## Proof and boundaries

- Compare extraction against the full Arelle receipt before using fact parity as evidence.
- Read label recovery with the rule's eligible set and the reasons for unrecovered labels.
- Use the reported sample, hardware and workload when discussing latency.
- Use both review-queue samples to explain why coverage affects filing clearance.
- Treat the app as a local workspace for new uploads. The public site shows selected saved evidence.
- Receive extracted XBRL and local linkbases. Direct inline HTML ingest is a separate feature.
- Keep financial filing quality and regulatory sign-off in the reviewer's own process.

[Benchmark scope](docs/benchmark-replay.md) · [Validation and open gates](docs/validation.md)
