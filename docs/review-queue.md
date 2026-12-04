# Use Herculean in a filing review

Run `herculean-review` before publishing a normalized filing batch. Give the command directories containing an extracted XBRL instance and its associated files. Each directory gets an independent decision and a record of the evidence.

```bash
python -m pip install .
herculean-review data/incoming/filing-a data/incoming/filing-b \
  --output data/review/queue.json
```

## Route the queue

| Status | Meaning | Review action |
| --- | --- | --- |
| `clear` | At least one calculation passed with no findings, skipped calculations, or parser coverage notes | Continue the remaining publishing controls. |
| `review` | A supported calculation or rule produced a finding | Compare the reported evidence with the source disclosure, then record the resolution. |
| `inconclusive` | The engine found no discrepancy and reported incomplete check coverage | Retrieve the missing inputs or inspect the coverage notes before approving. |
| `invalid` | The filing could not be loaded | Repair the batch input and rerun. |

Exit `2` takes precedence when an input is invalid. Otherwise, exit `1` signals one or more review or inconclusive entries. Exit `0` requires that every entry cleared these checks. The whole JSON report is written before the command exits. Omitting `--output` emits the same JSON on stdout.

## Reproduce a decision

Keep the input bundle, the returned SHA-256, and the `engine_version` and `rule_versions` fields together with the queue. A reviewer can use the filing folder and fact IDs to locate the flagged observation. For calculations, `calculation_exceptions` retains the parent and child values, contexts, weights, line locations, and intervals. Decimal values are strings so large amounts retain their exact precision.

A stock-class discrepancy enters the existing `findings` list and routes the filing to `review`. Its message includes member XML lines. The queue summary and `calculation_exceptions` describe summation-linkbase checks. Separate stock-class skip counts are available in the benchmark evaluation. [Stock-class benchmark](benchmark-replay.md#what-the-engine-recovered)

A filing with a wrong tag can still balance. For a selected item such as a note disclosure or a share count, supply its independent amount and unit to [the disclosure check](public-use-cases.md#reproduce). Keep original and amended submission IDs separate when replacing records downstream.
