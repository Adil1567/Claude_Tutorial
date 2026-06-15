# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## The WAT Architecture

This repo uses the **WAT framework** (Workflows, Agents, Tools): AI handles reasoning and orchestration; deterministic Python scripts handle execution.

- `workflows/` — Markdown SOPs defining objectives, required inputs, tool sequence, expected outputs, and edge case handling
- `tools/` — Python scripts for deterministic execution (API calls, data transforms, file ops)
- `.tmp/` — Temporary processing files; regenerable, never committed
- `.env` — API keys and credentials (never store secrets elsewhere)
- `credentials.json`, `token.json` — Google OAuth (gitignored)

## How to Operate

**Before writing new code**, check `tools/` for existing scripts that cover the task.

**To run a tool:**
```bash
python tools/<script_name>.py [args]
```
Environment variables are loaded from `.env` — use `python-dotenv` or `export $(cat .env)` before running.

**When a tool fails:**
1. Read the full error and trace
2. Fix and retest — if the script uses paid API calls, confirm before re-running
3. Update the relevant workflow with what you learned (rate limits, batch endpoints, timing quirks)

## Firecrawl MCP

A Firecrawl MCP server is configured for this project (`.mcp.json`). Use it for all web scraping, searching, and data gathering tasks.

Before using any Firecrawl tool, consult `workflows/firecrawl_cheatsheet.md` — it documents all available tools (`firecrawl_scrape`, `firecrawl_search`, `firecrawl_crawl`, `firecrawl_map`, `firecrawl_extract`, `firecrawl_interact`, `firecrawl_agent`, `firecrawl_monitor_*`), their parameters, and common patterns.

## Workflow Files

Workflows are the source of truth for what to do and how. Don't create or overwrite a workflow file without asking first — they're meant to be refined, not replaced.

## Deliverables

Final outputs go to cloud services (Google Sheets, Slides, etc.). Local files in `.tmp/` are disposable intermediates.
