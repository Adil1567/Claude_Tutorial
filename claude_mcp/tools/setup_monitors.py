"""
One-time setup: creates Firecrawl monitors for 5 major AI provider release pages.
Monitor IDs are saved to .tmp/monitor_ids.json for use by discover_models.py.

NOTE: Monitors can only be created interactively via MCP (not the REST API).
If you need to re-create monitors, run this script while Claude Code is active
with the Firecrawl MCP connector loaded.

Monitors already created (saved in .tmp/monitor_ids.json):
  anthropic  → https://platform.claude.com/docs/en/about-claude/models/overview
                https://www.anthropic.com/news
  openai     → https://help.openai.com/en/articles/9624314-model-release-notes
                https://help.openai.com/en/articles/6825453-chatgpt-release-notes
  google     → https://ai.google.dev/gemini-api/docs/models
                https://gemini.google/release-notes/
  Qwen       → https://qwenlm.github.io/blog/
                https://huggingface.co/Qwen
                https://qwen.ai/blog
  meta-llama → https://www.llama.com/
                https://ai.meta.com/blog/
                https://huggingface.co/meta-llama

To verify monitors are active:
    uv run python tools/setup_monitors.py --status
"""

import json
import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

OUTPUT_PATH = Path(__file__).parent.parent / ".tmp" / "monitor_ids.json"


def get_monitor_status(api_key: str, monitor_id: str) -> dict:
    resp = httpx.get(
        f"https://api.firecrawl.dev/v1/monitors/{monitor_id}",
        headers={"Authorization": f"Bearer {api_key}"},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json().get("data", {})


def main():
    api_key = os.getenv("FIRECRAWL_API_KEY")
    if not api_key:
        print("Error: FIRECRAWL_API_KEY not set in .env")
        sys.exit(1)

    if not OUTPUT_PATH.exists():
        print(f"No monitor_ids.json found at {OUTPUT_PATH}")
        print("Monitors must be created interactively via the Firecrawl MCP tool.")
        print("See the docstring at the top of this file for the list of monitors to create.")
        sys.exit(1)

    monitor_ids = json.loads(OUTPUT_PATH.read_text())
    print(f"Loaded {len(monitor_ids)} monitors from {OUTPUT_PATH}\n")

    for name, mid in monitor_ids.items():
        try:
            data = get_monitor_status(api_key, mid)
            status = data.get("status", "unknown")
            next_run = data.get("nextRunAt", "unknown")
            last_run = data.get("lastRunAt", "never")
            print(f"  {name:<15} [{status}]  next={next_run}  last={last_run}")
        except Exception as e:
            print(f"  {name:<15} [error] {e}")


if __name__ == "__main__":
    main()
