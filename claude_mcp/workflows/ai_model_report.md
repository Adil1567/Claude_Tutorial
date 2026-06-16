# Workflow: AI Model Report

## Objective

Discover the latest popular open-source LLMs trending in 2026, generate a structured HTML report, and email it to adil70722156@gmail.com.

Run this workflow every two weeks (scheduled: 1st and 15th of each month at 6 AM Almaty / 1 AM UTC).

---

## Required Inputs

- Firecrawl MCP tools (available via `.mcp.json`)
- `RESEND_API_KEY` set in `.env`

## Important Rules

- **Always use `uv run`** for all Python scripts — never bare `python`
- **Firecrawl format**: always `formats: ["markdown"]` — never `formats: ["extract"]` or `formats: ["query"]` (invalid)
- **No direct HTTP calls** to external hosts — all fetching goes through Firecrawl MCP

---

## Tool Sequence

### Step 1 — Build a candidate pool (run everything in parallel)

**Step 1a — Automated discovery**

```bash
uv run python tools/discover_models.py --days 14 --top 10
```

Writes `.tmp/candidates.json` with:
- HuggingFace Hub — newest non-quantized text-generation models (last 14 days, min 1k downloads)
- OpenRouter — 10 most recently added commercially-served models

> **Cloud note:** `discover_models.py` makes direct HTTP calls and will fail in the cloud environment. The cloud routine replaces this step with Firecrawl scrapes of 5 curated pages.

**Step 1b — Scrape 5 curated source pages (run in parallel)**

Use `firecrawl_scrape(url, formats: ["markdown"], onlyMainContent: true)` on each. Extract 15–20 model names/URLs per source to supplement Step 1a:

| # | URL | What to extract |
|---|-----|-----------------|
| 1 | `https://huggingface.co/models?pipeline_tag=text-generation&sort=trending` | Model org/name slugs |
| 2 | `https://openrouter.ai/models` | Open-weight model names |
| 3 | `https://ollama.com/library` | Model names (map to HF org/model) |
| 4 | `https://artificialanalysis.ai/models` | Model names from leaderboard |
| 5 | `https://openrouter.ai/api/v1/models` | Parse `data[].id` fields for org/model |

**Step 1c — Run 3 web searches**

Use `firecrawl_search` with each query to catch models trending on news/blogs:
- `"new open source large language model released 2026"`
- `"best new LLM benchmark 2026 huggingface"`
- `"open source model release announcement June 2026"`

**Step 1d — Check Qwen monitor**

Call `firecrawl_monitor_checks` with `monitorId: "019ecb24-0da8-753d-9e45-69e0e772c9be"`, `limit: 5`, `status: "completed"`. Read `diff.text` from each result and extract any Qwen model names.

**Ranking — select the top 10 final models:**
1. Models appearing in 2+ sources rank highest (cross-source = popular AND notable)
2. Among those, prefer models released or updated in the last 30 days
3. Fill remaining slots with single-source models that are newest by release date
4. Skip fine-tunes, GGUF quantizations, and merged models — base and instruct only

All final URLs must resolve to `https://huggingface.co/<org>/<model>`.

---

### Step 2 — Scrape each model card (run all 10 in parallel)

For each model use `firecrawl_scrape`:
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

### Step 3 — Scrape arXiv abstracts (run in parallel)

For each model that has an arXiv link, scrape the abstract:
```json
{
  "url": "https://arxiv.org/abs/<paper-id>",
  "formats": ["markdown"],
  "onlyMainContent": true
}
```

Extract a 2–3 sentence summary of the model architecture and key training innovations.

If no arXiv link, write a 2–3 sentence summary from the model card's overview section.

---

### Step 4 — Save raw data

Assemble a JSON array of all 10 models. **Do NOT pass it as a CLI argument** (shell escaping fails for large JSON). Instead:

1. Use the Write tool to write the JSON array to `.tmp/models_input.json`
2. Run:
```bash
uv run python tools/scrape_hf_models.py < .tmp/models_input.json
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
uv run python tools/generate_report.py
```

Reads `.tmp/models_raw.json`, writes `.tmp/report.html`.

---

### Step 6 — Send email

```bash
uv run python tools/send_email.py
```

Sends `.tmp/report.html` to adil70722156@gmail.com via Resend API (`RESEND_API_KEY` in `.env`).

---

## Edge Cases

| Situation | Action |
|-----------|--------|
| Model card scrape returns empty | Retry with `waitFor: 10000`, `proxy: "stealth"` |
| No vLLM section in model card | Set `vllm_serve` to `"See official docs: https://docs.vllm.ai"` |
| No arXiv paper linked | Summarise from model card overview |
| Resend API key missing/invalid | Check `RESEND_API_KEY` in `.env` |
| Fewer than 10 models found | Lower threshold — report on however many are available |
| Model is a fine-tune or GGUF quant | Skip it — base and instruct models only |

---

## Expected Output

Email sent via Resend to adil70722156@gmail.com with subject `AI Model Report — YYYY-MM-DD` containing an HTML report with one card per model covering all fields above.
