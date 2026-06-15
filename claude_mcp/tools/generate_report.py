"""
Reads .tmp/models_raw.json and renders an HTML email report to .tmp/report.html.

Usage:
    python tools/generate_report.py
"""

import json
from datetime import date
from pathlib import Path

from jinja2 import Template

INPUT_PATH = Path(__file__).parent.parent / ".tmp" / "models_raw.json"
OUTPUT_PATH = Path(__file__).parent.parent / ".tmp" / "report.html"

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AI Model Report — {{ report_date }}</title>
<style>
  body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #f5f5f5; margin: 0; padding: 24px; color: #1a1a1a; }
  .container { max-width: 860px; margin: 0 auto; }
  h1 { font-size: 24px; font-weight: 700; margin-bottom: 4px; }
  .subtitle { color: #666; font-size: 14px; margin-bottom: 32px; }
  .card { background: #fff; border-radius: 10px; padding: 24px; margin-bottom: 24px; box-shadow: 0 1px 4px rgba(0,0,0,0.08); }
  .card-header { display: flex; align-items: flex-start; justify-content: space-between; margin-bottom: 12px; }
  .model-name { font-size: 20px; font-weight: 700; }
  .model-name a { color: #1a1a1a; text-decoration: none; }
  .model-name a:hover { text-decoration: underline; }
  .arch-badge { font-size: 11px; font-weight: 600; padding: 3px 8px; border-radius: 20px; background: #e8f0fe; color: #1a73e8; white-space: nowrap; }
  .arch-badge.moe { background: #fce8f3; color: #c2185b; }
  .summary { font-size: 14px; color: #444; margin-bottom: 16px; line-height: 1.6; }
  .paper-link { font-size: 13px; color: #1a73e8; text-decoration: none; }
  .paper-link:hover { text-decoration: underline; }
  .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 16px; }
  .field label { font-size: 11px; font-weight: 600; text-transform: uppercase; color: #888; display: block; margin-bottom: 2px; }
  .field span { font-size: 14px; color: #1a1a1a; }
  .benchmarks { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }
  .bench-tag { background: #f0f4f8; border-radius: 6px; padding: 4px 10px; font-size: 13px; }
  .bench-tag strong { color: #1a73e8; }
  .section-title { font-size: 12px; font-weight: 600; text-transform: uppercase; color: #888; margin: 16px 0 8px; }
  .sampling-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
  .sampling-box { background: #f8f9fa; border-radius: 6px; padding: 10px 12px; }
  .sampling-box .mode { font-size: 11px; font-weight: 700; color: #666; margin-bottom: 6px; }
  .sampling-box .params { font-size: 12px; color: #333; line-height: 1.8; }
  pre { background: #1e1e2e; color: #cdd6f4; border-radius: 8px; padding: 14px; font-size: 12px; overflow-x: auto; white-space: pre-wrap; word-break: break-all; margin: 0; }
  .vllm-cmd { background: #1e1e2e; color: #a6e3a1; border-radius: 8px; padding: 12px 14px; font-size: 12px; font-family: monospace; margin-bottom: 4px; white-space: pre-wrap; word-break: break-all; }
  hr { border: none; border-top: 1px solid #eee; margin: 16px 0; }
  .footer { text-align: center; font-size: 12px; color: #aaa; margin-top: 32px; }
</style>
</head>
<body>
<div class="container">
  <h1>AI Model Report</h1>
  <p class="subtitle">{{ report_date }} &mdash; {{ models | length }} models</p>

  {% for m in models %}
  <div class="card">
    <div class="card-header">
      <div class="model-name">
        <a href="{{ m.url }}" target="_blank">{{ m.name }}</a>
      </div>
      <span class="arch-badge {% if m.architecture == 'MoE' %}moe{% endif %}">
        {{ m.architecture or 'Unknown' }}
      </span>
    </div>

    {% if m.architecture_summary %}
    <p class="summary">{{ m.architecture_summary }}</p>
    {% endif %}

    {% if m.paper_url %}
    <a class="paper-link" href="{{ m.paper_url }}" target="_blank">📄 Read Paper →</a>
    {% endif %}

    <div class="section-title">Specs</div>
    <div class="grid">
      <div class="field">
        <label>Parameters</label>
        <span>{{ m.parameters or '—' }}</span>
      </div>
      <div class="field">
        <label>Context Length</label>
        <span>{{ m.context_length or '—' }}</span>
      </div>
    </div>

    {% if m.benchmarks %}
    <div class="section-title">Benchmarks</div>
    <div class="benchmarks">
      {% for key, val in m.benchmarks.items() %}
      {% if val is not none %}
      <span class="bench-tag">{{ key }}: <strong>{{ val }}</strong></span>
      {% endif %}
      {% endfor %}
    </div>
    {% endif %}

    {% if m.sampling %}
    <div class="section-title">Sampling Parameters</div>
    <div class="sampling-grid">
      {% if m.sampling.thinking %}
      <div class="sampling-box">
        <div class="mode">🧠 Thinking Mode</div>
        <div class="params">
          {% for k, v in m.sampling.thinking.items() %}{{ k }}: {{ v }}<br>{% endfor %}
        </div>
      </div>
      {% endif %}
      {% if m.sampling.normal %}
      <div class="sampling-box">
        <div class="mode">💬 Normal Mode</div>
        <div class="params">
          {% for k, v in m.sampling.normal.items() %}{{ k }}: {{ v }}<br>{% endfor %}
        </div>
      </div>
      {% endif %}
    </div>
    {% endif %}

    {% if m.vllm_serve %}
    <div class="section-title">vLLM Serve</div>
    <div class="vllm-cmd">$ {{ m.vllm_serve }}</div>
    {% endif %}

    {% if m.quickstart_snippet %}
    <div class="section-title">Quickstart</div>
    <pre>{{ m.quickstart_snippet }}</pre>
    {% endif %}
  </div>
  {% endfor %}

  <p class="footer">Generated by Claude Code + Firecrawl &mdash; {{ report_date }}</p>
</div>
</body>
</html>
"""


def main():
    if not INPUT_PATH.exists():
        print(f"Error: {INPUT_PATH} not found. Run scrape_hf_models.py first.")
        raise SystemExit(1)

    models = json.loads(INPUT_PATH.read_text())
    report_date = date.today().isoformat()

    html = Template(TEMPLATE).render(models=models, report_date=report_date)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(html, encoding="utf-8")

    print(f"Report written to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
