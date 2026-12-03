# Recruiter walkthrough

Herculean Audit is a filing data-quality tool. It recomputes tagged financial totals and shows a reviewer which facts, calculation weights, and rounding assumptions produced a finding. The engine can run offline and replay the same evidence from a versioned record.

## A 30-second demo

1. Run the **Synthetic mismatch** case. Tagging shows assets of **$1,234,000**. Liabilities of **$800,000** plus equity of **$430,000** produce **$1,230,000**. The **$4,000** gap exceeds the **$1,500** maximum rounding gap.
2. Expand **Assets**. Point to the reporting context, each child's weight, and the source line numbers. A reviewer can reproduce the decision from the screen.
3. Open **Apple · FY 2023** and follow the SEC link. The reported figures pass the replay. Open **Evaluation** to show which checks have measured corpus results and which remain pending.

## What this changes in a real workflow

**Reporting team.** A reviewer can investigate a suspicious cell before a structured filing goes out. The panel narrows the question to the reported total, the contributions, and their precision. A mismatch could originate in an underlying number, an incorrect tag, a unit, or a relationship. The evidence gives the reviewer a place to start.

**Data engineering team.** A downstream pipeline can quarantine flagged records before emitting a chart or financial data product. Context identity is essential. SEC staff have observed facts tagged with dates carried over from a prior-period filing. A valid-looking number can land in the wrong time series. [SEC staff observations on context dates](https://www.sec.gov/newsroom/whats-new/osd-announcement-011422-incorrect-context-dates)

**Amendment tracking.** RTB Digital filed a Form 10-Q/A to correct a $15 million value that appeared correctly in the human-readable note but was tagged as shares in the machine-readable filing. Original and amended records need separate accession IDs so downstream users can trace what changed. The reviewed-disclosure check now reproduces the mismatch in a reconstruction when the reviewer selects the fact and supplies the expected USD unit. [RTB Digital amendment disclosure](https://www.sec.gov/Archives/edgar/data/1419275/000118518526004069/rtb10qa1063026.htm)

## Replays with actual public figures

| Source | Liabilities + equity | Reported assets | Result |
| --- | ---: | ---: | --- |
| Apple FY 2023 | $290.437B + $62.146B | $352.583B | Check passed |
| Microsoft FY 2023 | $205.753B + $206.223B | $411.976B | Check passed |

The two cases use published balance-sheet values in small reconstructed fixtures. These runs establish the selected identities only. [Apple 2023 10-K](https://www.sec.gov/Archives/edgar/data/320193/000032019323000106/aapl-20230930.htm), [Microsoft 2023 10-K](https://www.sec.gov/Archives/edgar/data/789019/000095017023035122/msft-20230630.htm)

## Portfolio copy

> Built a deterministic XBRL validation tool in Python that recomputes SEC filing totals with decimal rounding intervals, preserves versioned audit evidence in DuckDB, and exposes a FastAPI and React review workflow.

Four decisions worth being able to explain in an interview

- **Why Decimal?** Reported values and their uncertainty bounds have base-ten meaning. A floating-point approximation adds noise at the decision boundary.
- **Why context and unit?** A single concept can appear for different years, currencies, and business segments. Compare the wrong versions and correct numbers can produce a convincing false flag.
- **Why separate skips and failures?** Missing components leave a calculation underdetermined. A skip reports incomplete coverage. A failure means the available complete inputs disagree beyond rounding.
- **Why a constrained explainer?** A provider can choose which recorded evidence to emphasize. The audit and its citations remain reproducible without a model.

Lead with **Use cases → RTB Digital** when someone asks why the machine-readable version matters. The original and amendment stay distinct, the amount stays 15 million, and the unit changes from shares to USD. Then run **Synthetic mismatch** to show the independent calculation engine. [Public use cases](public-use-cases.md)
