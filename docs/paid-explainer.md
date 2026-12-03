# Optional paid explanation

The local demo uses deterministic templates. The opt-in Responses API adapter accepts only a choice of review focus and a key from the existing citation list. It receives rule identifiers and selection choices. User uploads are ineligible. The audit evidence remains the input to template rendering.

For an explicitly budgeted test, configure these values in the process environment. Use the API documentation and current provider pricing for the exact model and context size. [Responses API reference](https://developers.openai.com/api/reference/resources/responses/methods/create), [ChatGPT API pricing](https://openai.com/api/pricing/)

| Variable | Purpose |
| --- | --- |
| `HERCULEAN_ENABLE_PAID_EXPLAINER` | Set to `1` to enable the paid path |
| `OPENAI_API_KEY` | API credential |
| `HERCULEAN_OPENAI_MODEL` | Pinned model ID |
| `HERCULEAN_OPENAI_CONTEXT_TOKENS` | Full model context limit used to budget worst-case input |
| `HERCULEAN_OPENAI_INPUT_USD_PER_MILLION` | Input token price at the undiscounted rate |
| `HERCULEAN_OPENAI_OUTPUT_USD_PER_MILLION` | Output token price |
| `HERCULEAN_LLM_CAP_USD` | Local spend ceiling, default `20` |

Restart the API, run a stored eligible filing, and select **Explain first finding (paid)** when a finding appears. An API caller can send `{"filing_id": "sample-mismatch", "explain": true}` to `POST /audit`. The ledger reserves a maximum amount before the request and records usage after the response. Uncertain requests retain their reservation. This preview validates the behavior with mock requests.
