# Workflow: AI Model Report

## Objective

Scrape the latest popular open-source LLMs released or trending in 2026 from HuggingFace, generate a structured HTML report, and email it to adil70722156@gmail.com.

Run this workflow every two weeks (scheduled: Monday 6 AM).

---

## Required Inputs

- Firecrawl MCP tools (available via `.mcp.json`)
- `credentials.json` in project root (Google OAuth — one-time setup)
- `token.json` in project root (auto-generated on first auth run)

---

## Tool Sequence

### Step 1 — Discover recent models

**Step 1a — Discover from HuggingFace and OpenRouter (automated)**

```bash
python tools/discover_models.py --days 14 --top 10
```

Writes `.tmp/candidates.json` with:
- HuggingFace Hub — newest non-quantized text-generation models (last 14 days, min 1k downloads)
- OpenRouter — 10 most recently added commercially-served models

**Step 1b — Check Qwen monitor for new announcements (Claude MCP)**

Call `firecrawl_monitor_checks` for the Qwen monitor (ID in `.tmp/monitor_ids.json`):

| Provider | Monitor ID |
|----------|-----------|
| Qwen | `019ecb24-0da8-753d-9e45-69e0e772c9be` |

Call `firecrawl_monitor_checks` with `monitorId: "019ecb24-0da8-753d-9e45-69e0e772c9be"`, `limit: 5`, `status: "completed"`. Read the `diff.text` field of each recent check and extract any Qwen model names mentioned. Add these as additional candidates (with `source_url` from the check) to your scraping list alongside `.tmp/candidates.json`.

If fewer than 5 total candidates are found, re-run Step 1a with `--days 30`.

---

### Step 2 — Scrape each model card

For each model, use `firecrawl_scrape`:
```json
{
  "url": "https://huggingface.co/<org>/<model>",
  "formats": ["markdown"],
  "onlyMainContent": true,
  "waitFor": 5000
}
```

If the result is empty or minimal, retry with `waitFor: 10000` and `proxy: "stealth"`.

From each model card extract:
- Full model name and HuggingFace URL
- Total parameters and active parameters (if MoE)
- Architecture type: `MoE` or `Dense`
- Context length (native and extended if YaRN/RoPE)
- Benchmark scores (MMLU, MATH, HumanEval, or whatever is listed)
- vLLM serve command (look for `vllm serve` in the card)
- Recommended sampling parameters: Temperature, TopP, TopK, MinP — separately for thinking/non-thinking modes if applicable
- Transformers quickstart Python snippet
- Link to arXiv paper (look for `arxiv.org/abs/` in the card)

---

### Step 3 — Scrape architecture summary (if paper link found)

For each model that has an arXiv link, scrape the abstract:
```json
{
  "url": "https://arxiv.org/abs/<paper-id>",
  "formats": ["query"],
  "queryOptions": {
    "prompt": "Summarise the model architecture and key training innovations in 2-3 sentences.",
    "mode": "freeform"
  }
}
```

If no arXiv link, write a 2–3 sentence summary from the model card's overview section.

---

### Step 4 — Save raw data

Once all models are scraped, assemble a JSON array and run:

```bash
python tools/scrape_hf_models.py '<json-array-string>'
```

This writes `.tmp/models_raw.json`. Each entry must match this schema:
```json
{
  "name": "Qwen3-235B-A22B",
  "url": "https://huggingface.co/Qwen/Qwen3-235B-A22B",
  "parameters": "235B total, 22B active",
  "architecture": "MoE",
  "context_length": "32,768 native / 131,072 with YaRN",
  "architecture_summary": "2-3 sentence description of design and training.",
  "paper_url": "https://arxiv.org/abs/2505.09388",
  "benchmarks": { "MMLU": 68.18, "MATH": 0.0 },
  "vllm_serve": "vllm serve Qwen/Qwen3-235B-A22B --enable-reasoning --reasoning-parser deepseek_r1",
  "sampling": {
    "thinking": { "temperature": 0.6, "top_p": 0.95, "top_k": 20, "min_p": 0 },
    "normal":   { "temperature": 0.7, "top_p": 0.8,  "top_k": 20, "min_p": 0 }
  },
  "quickstart_snippet": "from transformers import ..."
}
```

Use `null` for any field not found on the model card.

---

### Step 5 — Generate HTML report

```bash
python tools/generate_report.py
```

Reads `.tmp/models_raw.json`, writes `.tmp/report.html`.

---

### Step 6 — Send email

```bash
python tools/send_email.py
```

Sends `.tmp/report.html` to adil70722156@gmail.com via Gmail API.

If you see a token error, run:
```bash
python tools/send_email.py --reauth
```

---

## Edge Cases

| Situation | Action |
|-----------|--------|
| Model card scrape returns empty | Retry with `waitFor: 10000`, `proxy: "stealth"` |
| No vLLM section in model card | Set `vllm_serve` to `"See official docs: https://docs.vllm.ai"` |
| No arXiv paper linked | Summarise from model card overview |
| Gmail token expired | Run `python tools/send_email.py --reauth` |
| Fewer than 5 models found | Run Search B with broader terms before giving up |
| Model is a fine-tune or GGUF quant | Skip it — base and instruct models only |

---

## Expected Output

Email to adil70722156@gmail.com with subject `AI Model Report — YYYY-MM-DD` containing an HTML report with one card per model covering all fields above.
