# Public use cases

Run the app’s **Use cases** view or replay the examples locally. The check reads an extracted XBRL fact selected by ID and compares its exact value, canonical measurement unit and optional reporting instant with an independently reviewed disclosure. Each case records both the observation that needs review and a matching observation.

| Workflow | Example | Reviewer action |
| --- | --- | --- |
| Pre-filing QA and amendment review | RTB Digital’s $15 million cap tagged as shares | Review the choice of concept and unit, then reconcile the corrected accession before updating downstream data |
| Ingestion quality control | SEC staff example of 555,555,000 shares scaled down to 555,555 | Hold the affected fact for review before publishing shares outstanding |
| Time-series publishing | Apple’s $29.965 billion cash balance deliberately assigned to the prior reporting instant | Preserve the prior-year observation and route the period mismatch for correction |

## Unit

RTB Digital’s original quarterly filing disclosed the amount correctly in Note 2. Its amendment confirmed that the original tag used a share-based concept and unit. The replay reconstructs both observations using the same numeric value with different units. The reviewed USD expectation sends the shares observation to review and matches the amendment. [Original 10-Q](https://www.sec.gov/Archives/edgar/data/1419275/000118518526003545/rtb10q063026.htm), [Amended 10-Q/A](https://www.sec.gov/Archives/edgar/data/1419275/000118518526004069/rtb10qa1063026.htm)

## Scale

The SEC described a case where 555,555,000 shares were tagged as 555,555 shares. Both observations in this reconstruction use the same shares measure, and the amount check identifies the 1,000-fold difference. The filing identity and reporting date in the fixture are illustrative. [SEC staff observation](https://www.sec.gov/newsroom/whats-new/osd-announcement-2210-dqreminder-entitycommonstocksharesoutstanding)

## Period

Apple’s FY 2023 filing reports $29.965 billion of cash and cash equivalents as of September 30, 2023. The replay deliberately moves the observation to September 24, 2022, to illustrate a class of context-date error described by SEC staff. The original Apple disclosure is the reference for the correct observation. [Apple FY 2023 10-K](https://www.sec.gov/Archives/edgar/data/320193/000032019323000106/aapl-20230930.htm), [SEC staff observation](https://www.sec.gov/newsroom/whats-new/osd-announcement-011422-incorrect-context-dates)

## Reproduce

```bash
PYTHONPATH=src python scripts/replay_use_cases.py --fixtures data/use-case-replays
PYTHONPATH=src python scripts/check_disclosure.py data/use-case-replays/rtb-digital-1.xml \
  --fact-id reviewed-fact --value 15000000 --unit USD
```

The CLI uses exit code 0 for a match, 1 for a discrepancy or unavailable fact, and 2 for an invalid input. The fixture IDs and XML lines refer to the reconstructed instances. This workflow requires a reviewed expectation and a selected fact ID. Corpus-wide detection still needs its own evaluation.
