"""
Accepts a JSON array of model data (scraped by Claude via Firecrawl) and writes
it to .tmp/models_raw.json for downstream processing.

Usage:
    # Preferred — avoids shell escaping issues with large JSON:
    python tools/scrape_hf_models.py < .tmp/models_input.json

    # Legacy — CLI arg (only safe for small JSON without quotes/newlines):
    python tools/scrape_hf_models.py '<json-array-string>'
"""

import json
import os
import sys
from pathlib import Path


REQUIRED_FIELDS = [
    "name", "url", "parameters", "architecture", "context_length",
    "architecture_summary", "paper_url", "benchmarks",
    "vllm_serve", "sampling", "quickstart_snippet",
]

OUTPUT_PATH = Path(__file__).parent.parent / ".tmp" / "models_raw.json"


def validate_model(model: dict, index: int) -> dict:
    for field in REQUIRED_FIELDS:
        if field not in model:
            print(f"  Warning: model[{index}] missing field '{field}', setting to null")
            model[field] = None
    return model


def main():
    if len(sys.argv) >= 2:
        raw = sys.argv[1]
    elif not sys.stdin.isatty():
        raw = sys.stdin.read()
    else:
        print("Usage: python tools/scrape_hf_models.py '<json-array-string>'")
        print("       python tools/scrape_hf_models.py < .tmp/models_input.json")
        sys.exit(1)

    try:
        models = json.loads(raw)
    except json.JSONDecodeError as e:
        print(f"Error: invalid JSON input — {e}")
        sys.exit(1)

    if not isinstance(models, list):
        print("Error: input must be a JSON array of model objects")
        sys.exit(1)

    validated = [validate_model(m, i) for i, m in enumerate(models)]

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(validated, indent=2, ensure_ascii=False))

    print(f"Saved {len(validated)} models to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
