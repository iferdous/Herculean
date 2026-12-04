# Optional paid explanation

The local demo uses deterministic templates. The opt-in Responses API adapter accepts only a choice of review focus and a key from the existing citation list. It receives rule identifiers and selection choices. User uploads are ineligible. The audit evidence remains the input to template rendering.

For an explicitly budgeted test, configure these values in the process environment. Use the API documentation and current provider pricing for the exact model and context size. [Responses API reference](https://developers.openai.com/api/reference/resources/responses/methods/create), [ChatGPT API pricing](https://openai.com/api/pricing/)

| Variable | Purpose |
| --- | --- |
| `HERCULEAN_ENABLE_PAID_EXPLAINER` | Set to `1` to enable the paid path |
| `OPENAI_API_KEY` | API credential |
| `HERCULEAN_OPENAI_MODEL` | Pinned model ID |
| `HERCULEAN_OPENAI_CONTEXT_TOKENS` | Model context limit used to check the reserved input and output allowance |
| `HERCULEAN_OPENAI_INPUT_USD_PER_MILLION` | Input token price at the undiscounted rate |
| `HERCULEAN_OPENAI_OUTPUT_USD_PER_MILLION` | Output token price |
| `HERCULEAN_LLM_CAP_USD` | Local spend ceiling, default `20` |

Restart the API, run a stored eligible filing, and select **Explain first finding (paid)** when a finding appears. An API caller can send `{"filing_id": "sample-mismatch", "explain": true}` to `POST /audit`.

## How the reservation works

The adapter sizes the serialized UTF-8 request, including the instructions, structured-output schema, and up to 24 selectable evidence keys. It uses one estimated input token per byte, adds 128 tokens for request framing, then applies 20% headroom and rounds up. It prices that estimate at the configured undiscounted input rate and adds the price of 64 output tokens.

```text
input allowance = ceil((request bytes + 128) × 1.20)
reserved USD = (input allowance × input rate + 64 × output rate) / 1,000,000
```

For the synthetic balance finding, the adapter serialized 758 bytes and reserved an input allowance of 1,064 tokens. At the published GPT-5.2 rates of $1.75 per million input tokens and $14 per million output tokens, the reservation is **$0.002758**. That is the estimate from the shipped adapter with `gpt-5.2-2025-12-11`. [OpenAI model pricing](https://developers.openai.com/api/docs/models/gpt-5.2)

The adapter checks the model context allowance and the $0.10 per-filing limit before reserving against the ledger’s default $20 spend cap. After the response, the ledger records billed usage. Uncertain requests retain their reservation. Tests exercise these paths with a mocked HTTP transport. Live provider usage and citation accuracy remain unmeasured.
