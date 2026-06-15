# Firecrawl MCP Cheatsheet

MCP server: `firecrawl` (HTTP, project-scoped via `.mcp.json`)
Prefix for all tools: `mcp__firecrawl__`

---

## Tool Decision Guide

```
Need to search the web (don't know the URL)?  → firecrawl_search
Know the exact URL, one page?                 → firecrawl_scrape
Page requires clicking / form interaction?    → firecrawl_scrape → firecrawl_interact
Need all pages from a site?                   → firecrawl_crawl
Need to discover URLs on a site?              → firecrawl_map
Need structured data from known pages?        → firecrawl_extract
Scrape failed / JS-heavy / unknown URL?       → firecrawl_map (search param) → firecrawl_scrape
Complex multi-site research, no known URL?    → firecrawl_agent (async, slow)
Monitor a page for changes over time?         → firecrawl_monitor_create
```

---

## 1. `firecrawl_scrape` — Scrape a single URL

**Default choice for any known URL.**

```json
{
  "url": "https://example.com/page",
  "formats": ["markdown"],
  "onlyMainContent": true,
  "waitFor": 5000
}
```

### Key parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `url` | string | Target URL (required) |
| `formats` | array | `"markdown"` (full page), `"json"` (structured), `"screenshot"`, `"links"`, `"summary"`, `"html"` |
| `onlyMainContent` | bool | Strip nav/footer/sidebar — use `true` for articles/docs |
| `waitFor` | number | Ms to wait for JS render (use 5000–10000 for SPAs) |
| `proxy` | string | `"basic"` (default), `"stealth"`, `"enhanced"`, `"auto"` |
| `mobile` | bool | Simulate mobile browser |
| `maxAge` | number | Max cache age in seconds |

### Format: `"json"` — extract specific fields

Use JSON when you want specific data points, not the full page:

```json
{
  "url": "https://example.com/product",
  "formats": ["json"],
  "jsonOptions": {
    "prompt": "Extract product name, price, and description",
    "schema": {
      "type": "object",
      "properties": {
        "name": { "type": "string" },
        "price": { "type": "number" },
        "description": { "type": "string" }
      }
    }
  }
}
```

### Format: `"query"` — answer a specific question from the page

```json
{
  "url": "https://example.com/docs",
  "formats": ["query"],
  "queryOptions": {
    "prompt": "What are the rate limits for the API?",
    "mode": "freeform"
  }
}
```

### When scrape returns empty

1. Add `"waitFor": 5000` to `10000` (JS-heavy site)
2. Use `firecrawl_map` with `search` to find the right URL
3. Try `"proxy": "stealth"` for bot-protected sites

---

## 2. `firecrawl_search` — Web search

**Use this instead of built-in web search — returns richer content.**
After using results, call `firecrawl_search_feedback` with the search ID (refunds 1 credit).

```json
{
  "query": "Qwen3 model benchmarks 2025",
  "limit": 5,
  "sources": [{ "type": "web" }],
  "scrapeOptions": {
    "formats": ["markdown"],
    "onlyMainContent": true
  }
}
```

### Key parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `query` | string | Search query, supports operators (required) |
| `limit` | number | Number of results (default: 5) |
| `sources` | array | `[{"type": "web"}]`, `[{"type": "news"}]`, `[{"type": "images"}]` |
| `includeDomains` | array | Restrict to specific domains e.g. `["github.com"]` |
| `excludeDomains` | array | Block domains |
| `location` | string | Localize results e.g. `"US"` |
| `scrapeOptions` | object | Same options as `firecrawl_scrape` — fetches full page content per result |

### Search operators

| Operator | Example | Effect |
|----------|---------|--------|
| `""` | `"exact phrase"` | Exact match |
| `-` | `-site:reddit.com` | Exclude domain |
| `site:` | `site:github.com` | Only from this domain |
| `inurl:` | `inurl:changelog` | Word must appear in URL |
| `intitle:` | `intitle:Qwen3` | Word must appear in title |
| `related:` | `related:openai.com` | Similar to domain |

---

## 3. `firecrawl_crawl` — Crawl multiple pages

**For comprehensive extraction across a whole site or section. Async — returns a job ID.**

```json
{
  "url": "https://docs.example.com/api",
  "maxDiscoveryDepth": 2,
  "limit": 20,
  "allowExternalLinks": false,
  "deduplicateSimilarURLs": true,
  "sitemap": "include",
  "scrapeOptions": {
    "formats": ["markdown"],
    "onlyMainContent": true
  }
}
```

Then check progress:
```json
{ "id": "<job-id-returned>" }
```
→ `firecrawl_check_crawl_status`

### Key parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `url` | string | Start URL (required) |
| `maxDiscoveryDepth` | number | How deep to follow links (keep ≤3 to avoid token overflow) |
| `limit` | number | Max pages to crawl (keep ≤50 for safety) |
| `includePaths` | array | Only crawl URLs matching these patterns |
| `excludePaths` | array | Skip URLs matching these patterns |
| `allowExternalLinks` | bool | Follow links to other domains (default: false) |
| `deduplicateSimilarURLs` | bool | Skip near-duplicate URLs |
| `sitemap` | string | `"include"` uses sitemap for discovery, `"only"` uses only sitemap |

**Warning:** Do not use `/*` wildcard — can cause runaway crawls.

---

## 4. `firecrawl_map` — Discover URLs on a site

**Use before crawling, or when scrape returns empty content and you need to find the right page.**

```json
{
  "url": "https://docs.example.com",
  "search": "authentication",
  "limit": 50
}
```

### Key parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `url` | string | Root URL to map (required) |
| `search` | string | Filter results to URLs/pages matching this keyword |
| `limit` | number | Max URLs to return |
| `includeSubdomains` | bool | Include subdomains in map |
| `sitemap` | string | `"include"`, `"skip"`, or `"only"` |

**Returns:** Array of URLs. Feed the right one to `firecrawl_scrape`.

---

## 5. `firecrawl_extract` — Structured extraction from multiple URLs

**For pulling the same structured data from multiple pages at once.**

```json
{
  "urls": [
    "https://example.com/product/1",
    "https://example.com/product/2"
  ],
  "prompt": "Extract product name, price, and availability",
  "schema": {
    "type": "object",
    "properties": {
      "name": { "type": "string" },
      "price": { "type": "number" },
      "inStock": { "type": "boolean" }
    },
    "required": ["name", "price"]
  }
}
```

### Key parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `urls` | array | List of URLs to extract from (required) |
| `prompt` | string | Natural language extraction instruction |
| `schema` | object | JSON Schema defining the output shape |
| `allowExternalLinks` | bool | Follow links outside provided URLs |
| `enableWebSearch` | bool | Let Firecrawl supplement with web search |
| `includeSubdomains` | bool | Include subdomains |

---

## 6. `firecrawl_interact` — Interact with a live browser session

**For pages that require clicks, form fills, or JS navigation. Must use a `scrapeId` from a prior `firecrawl_scrape` call.**

```json
{
  "scrapeId": "<id-from-scrape-metadata>",
  "prompt": "Click the 'Load more' button and extract all visible product names",
  "timeout": 30
}
```

Or with code:
```json
{
  "scrapeId": "<id-from-scrape-metadata>",
  "code": "agent-browser click @e5",
  "language": "bash",
  "timeout": 60
}
```

**Workflow:**
1. `firecrawl_scrape` the page → note the `scrapeId` in the response metadata
2. `firecrawl_interact` using that `scrapeId`

---

## 7. `firecrawl_agent` — Autonomous research agent

**Last resort for complex, multi-site research where URLs are unknown. Async — slow (1–5 min).**

```json
{
  "prompt": "Find the top 5 open-source LLM models released in 2025, their parameter counts, and benchmark scores on MMLU",
  "schema": {
    "type": "object",
    "properties": {
      "models": {
        "type": "array",
        "items": {
          "properties": {
            "name": { "type": "string" },
            "parameters": { "type": "string" },
            "mmlu_score": { "type": "number" }
          }
        }
      }
    }
  }
}
```

Then poll every 15–30s:
```json
{ "id": "<job-id>" }
```
→ `firecrawl_agent_status`

**Expected wait times:** 30s–1min (simple), 2–5min (complex), 5min+ (deep research).

---

## 8. `firecrawl_monitor_create` — Monitor a page for changes

**For tracking a page over time and getting notified when it changes.**

```json
{
  "page": "https://example.com/pricing",
  "goal": "Alert when pricing tiers or prices change. Ignore cosmetic/layout changes.",
  "scheduleText": "every 1 hour",
  "email": "adil70722156@gmail.com"
}
```

### Key parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `page` / `pages` | string/array | URL(s) to monitor |
| `goal` | string | Plain English — what changes matter |
| `scheduleText` | string | e.g. `"every 30 minutes"`, `"every day at 9am"` |
| `email` | string | Email for change summaries |
| `webhookUrl` | string | POST notifications here on changes |

Manage monitors: `firecrawl_monitor_list`, `firecrawl_monitor_get`, `firecrawl_monitor_update`, `firecrawl_monitor_delete`, `firecrawl_monitor_run`, `firecrawl_monitor_check`, `firecrawl_monitor_checks`.

---

## Common Patterns

### Scrape a JS-heavy SPA
```json
{
  "url": "https://spa-site.com/dashboard",
  "formats": ["markdown"],
  "onlyMainContent": true,
  "waitFor": 8000,
  "proxy": "stealth"
}
```

### Find a specific doc page then scrape it
```json
// Step 1 — map
{ "url": "https://docs.example.com", "search": "rate limits" }

// Step 2 — scrape the URL returned
{ "url": "<url-from-map>", "formats": ["markdown"], "onlyMainContent": true }
```

### Search news then get full article content
```json
{
  "query": "OpenAI GPT-5 release",
  "sources": [{ "type": "news" }],
  "limit": 3,
  "scrapeOptions": { "formats": ["markdown"], "onlyMainContent": true }
}
```

### Extract prices from multiple product pages
```json
{
  "urls": ["https://shop.com/item/1", "https://shop.com/item/2"],
  "prompt": "Extract product name and price",
  "schema": { "type": "object", "properties": { "name": {"type":"string"}, "price": {"type":"number"} } }
}
```
