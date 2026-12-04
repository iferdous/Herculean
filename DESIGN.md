# Design

## Layout and reading order

The workspace follows a filing review. Pick the source, read the verdict and follow the original tagged facts.
The public route opens on the NFiniTi operating-cash-flow discrepancy. Case URLs preserve that choice when shared.
The evidence sheet carries the decision. Navigation, source metadata and secondary actions sit outside the main calculation body.

| Surface | What it must show first |
| --- | --- |
| Filing audit | The selected filing, source provenance, and the most relevant calculation evidence. |
| Use cases | The operating problem and side-by-side facts from the original and corrected disclosure. |
| Benchmarks | The result and its scope, with receipts close to the numbers. |
| About | The workflow, supported data, and authoritative sources. |

## Tokens

| Token | Value | Purpose |
| --- | --- | --- |
| Paper | `#f5f4ee` | App background. |
| Sheet | `#fffef9` | Evidence and calculation surfaces. |
| Ink | `#172d2b` | Primary type. |
| Subtle ink | `#50615a` | Context and source metadata. |
| Rail | `#142b2a` | Masthead and NFiniTi cash-flow chart. |
| Accent | `#205747` | Links, primary actions and connected state. |
| Accent tint | `#e5eee3` | Selected filing and passing states. |
| Alert | `#8a3924` | Review text. |
| Alert tint | `#f8ebe0` | Review background. |
| Caution | `#6d531d` | Coverage and skip text. |
| Caution tint | `#f5edd8` | Coverage and skip background. |
| Line | `#d2d8cd` | Table dividers and sheet edges. |
| Strong line | `#a7b4a8` | Section boundaries and inputs. |

Use Newsreader Variable for major headings and Public Sans Variable for controls and prose.
Use the system monospace stack and tabular numerals for source code and aligned amounts.
Preserve the original numerical precision. The bar widths may approximate the data for illustration.
Retain spaces and readable word wrapping in expanded concept names. Put the exact tagged name on the element's title when the displayed label is shortened.

## Evidence sheet

- Pair the case title with its source date and accession where available, then link to the SEC filing.
- Put the reported and recomputed values on the same baseline. The NFiniTi plot uses one zero line and two opposing bars.
- Keep the absolute gap and rounding tolerance near the plot. A later reader can check both before deciding how to interpret a mismatch.
- Keep the signed weight and the source line in the same row as the child value.
- Start the principal calculation open. Use native disclosure controls for other periods, finding details and XML excerpts.
- Use the word **Skipped** when inputs prevent the test. Preserve the underlying reason inside the calculation disclosure.
- Identify saved EDGAR cases, original imports, synthetic fixtures and reconstructed disclosure replays in their source metadata.
- Label counts as selected when the saved case shows an extract of a larger audit.

## Connection and audit states

| State | What the user sees |
| --- | --- |
| Live API connected | Connected badge, upload controls and local file choices. |
| Checking API | A pending status and the saved case during the check. |
| Saved demo only | Persistent badge and a source note on the saved benchmark. |
| Connected, evaluation pending | The saved benchmark explains that the local evaluation has no results yet. |
| Upload failure | A short inline message near the upload control. |
| Source excerpt unavailable | A local message inside the excerpt disclosure. |

Pair every verdict with text. The color supports scanning after the meaning is established.
Keep request details in the developer console and operational instructions in the UI.
Return keyboard focus to the main region after workspace navigation. Preserve visible focus inside selected controls.

## Responsive behavior

- Center the workspace at up to 1,200 px. The wider view gives the filing list and evidence sheet separate columns.
- At 740 px and below, stack the content and change the filing list to a native select.
- Keep the connection status at the top on narrow screens. The GitHub link moves to the footer to leave room for the navigation labels.
- Keep numeric tables within their own horizontal scrolling region. Body text and case labels wrap at the viewport width.
- Check narrow screens with the longest connection label and a long XBRL concept visible.
- Use tab order, visible disclosure controls and exact-value labels to keep the plot usable without a mouse.

## Benchmark page

Show fact extraction, known-label recovery and local timing with their measured denominators.
Keep the receipt link near its figures. Label the pinned benchmark cohort and supported rule scope where they affect interpretation.
A rule row with partial recovery links to the breakdown so a reader can see skips and unmatched calculations.

[CSS and breakpoints](frontend/src/style.css) · [Browser smoke checks](frontend/tests/smoke.mjs)
