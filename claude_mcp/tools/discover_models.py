"""
Discovers the latest text-generation models from two independent sources:
  1. HuggingFace Hub — top 10 newest non-quantized models (last 14 days)
  2. OpenRouter — top 10 most recently added models

Merges and deduplicates into .tmp/candidates.json.

Usage:
    python tools/discover_models.py [--days 14] [--top 10]
"""

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
from huggingface_hub import HfApi

EXCLUDE_TAGS = {"gguf", "ggml", "awq", "gptq", "bnb", "quantized", "merged", "4bit", "8bit"}

MAJOR_ORGS = {
    "google", "mistralai", "Qwen", "deepseek-ai", "microsoft", "nvidia",
    "openai", "meta-llama", "stabilityai", "black-forest-labs", "unsloth",
    "sentence-transformers", "allenai", "ibm-granite", "bigscience", "THUDM",
    "01-ai", "NousResearch", "teknium", "lmstudio-community", "mlx-community",
    "openbmb", "TencentARC", "ByteDance", "moonshotai", "MiniMaxAI",
    "zai-org", "apple", "amazon", "anthropic",
}
OUTPUT_PATH = Path(__file__).parent.parent / ".tmp" / "candidates.json"


def get_hf_top(days: int = 14, top: int = 10, min_downloads: int = 1000, major_orgs_only: bool = False) -> list[dict]:
    api = HfApi()
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    models = list(api.list_models(
        pipeline_tag="text-generation",
        sort="lastModified",
        limit=300,
        expand=["lastModified", "downloads", "tags"],
    ))
    # Normalize MAJOR_ORGS to lowercase for case-insensitive matching
    major_orgs_lower = {o.lower() for o in MAJOR_ORGS}
    recent = [
        m for m in models
        if m.lastModified and m.lastModified > cutoff
        and (m.downloads or 0) >= min_downloads
        and not EXCLUDE_TAGS.intersection(set(m.tags or []))
        and (not major_orgs_only or (m.id.split("/")[0].lower() if "/" in m.id else "").lower() in major_orgs_lower)
    ]
    # Sort by downloads descending to get the most popular of the recent batch
    recent.sort(key=lambda m: m.downloads or 0, reverse=True)
    return [
        {
            "name": m.id.split("/")[-1],
            "hf_url": f"https://huggingface.co/{m.id}",
            "org": m.id.split("/")[0] if "/" in m.id else "",
            "downloads": m.downloads or 0,
            "last_modified": m.lastModified.isoformat() if m.lastModified else None,
            "tags": m.tags or [],
            "source": "huggingface",
        }
        for m in recent[:top]
    ]


def get_openrouter_top(top: int = 10) -> list[dict]:
    resp = httpx.get("https://openrouter.ai/api/v1/models", timeout=10)
    resp.raise_for_status()
    models = resp.json()["data"]

    # Sort by created timestamp descending (newest first)
    models.sort(key=lambda m: m.get("created", 0), reverse=True)

    results = []
    for m in models[:top]:
        model_id = m["id"]  # e.g. "mistralai/mistral-7b-instruct"
        org = model_id.split("/")[0] if "/" in model_id else ""
        name = model_id.split("/")[-1] if "/" in model_id else model_id
        hf_url = f"https://huggingface.co/{org}/{name}" if org else None
        created = m.get("created")
        results.append({
            "name": name,
            "hf_url": hf_url,
            "org": org,
            "openrouter_id": model_id,
            "context_length": m.get("context_length"),
            "created": datetime.fromtimestamp(created, tz=timezone.utc).isoformat() if created else None,
            "source": "openrouter",
        })
    return results


def merge(*sources: list[dict]) -> list[dict]:
    seen: set[str] = set()
    merged = []
    for source in sources:
        for entry in source:
            key = entry["name"].lower()
            if key not in seen:
                seen.add(key)
                merged.append(entry)
    return merged


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=14, help="HF lookback window in days")
    parser.add_argument("--top", type=int, default=10, help="Top N from each source")
    parser.add_argument("--min-downloads", type=int, default=1000, help="Minimum HF downloads to include")
    parser.add_argument("--major-orgs-only", action="store_true", help="Only include models from major known orgs")
    args = parser.parse_args()

    org_filter_label = " (major orgs only)" if args.major_orgs_only else ""
    print(f"[HuggingFace] Fetching top {args.top} newest text-generation models (last {args.days} days, min {args.min_downloads:,} downloads{org_filter_label})...")
    hf = get_hf_top(days=args.days, top=args.top, min_downloads=args.min_downloads, major_orgs_only=args.major_orgs_only)
    print(f"  → {len(hf)} models")
    for c in hf:
        print(f"    {c['name']:<50} {c['downloads']:>10,} downloads")

    print(f"\n[OpenRouter] Fetching top {args.top} most recently added models...")
    or_ = get_openrouter_top(top=args.top)
    print(f"  → {len(or_)} models")
    for c in or_:
        print(f"    {c['name']:<50} created {c['created']}")

    candidates = merge(hf, or_)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(candidates, indent=2, default=str))

    print(f"\nTotal unique candidates: {len(candidates)} → {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
