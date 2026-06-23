---
name: learn
description: Use when someone asks to learn, study, or understand a topic; teach me X; explain X with examples; create a study guide for X; or generate educational content with examples and a quiz about X.
argument-hint: <topic>
---

## What This Skill Does

Generates a deep educational module for a given topic, grounded in real web sources and papers. Tailored to an experienced CS/AI developer (CS + Data Science degree, ~2 years AI engineering experience). Assumes solid fundamentals — skip basics, use technical vocabulary, prefer code examples.

Invoke with `/learn <topic>` or naturally: "teach me attention mechanisms", "explain RLHF with examples and a quiz".

For Firecrawl tool reference, see [firecrawl_cheatsheet.md](firecrawl_cheatsheet.md).

---

## Steps

### Step 1 — Identify the topic
Use `` if provided; otherwise infer from the conversation. If too vague, ask one clarifying question before proceeding.

### Step 2 — Web research (always before generating content)
Do NOT rely on training knowledge alone. Use Firecrawl to gather current, authoritative sources:

1. Run `firecrawl_search` with these queries (run all three):
   - `"<topic>" explanation how it works deep dive`
   - `"<topic>" original paper OR research`
   - `"<topic>" python implementation example`
2. Scrape the 2–3 most relevant results with `firecrawl_scrape` to get full content.
3. For academic topics, also use `firecrawl_research_search_papers` to find the original paper, then `firecrawl_research_read_paper` to read it.
4. Extract from sources: the real mechanism, known failure modes, recent developments (post-2022), and real implementation details.
5. Synthesize — use these sources as the factual backbone. Cite them in the output.

See [firecrawl_cheatsheet.md](firecrawl_cheatsheet.md) for tool usage details.

### Step 3 — Generate the educational module
Using research from Step 2, produce the full markdown document (see Output Structure below). Go deep.

### Step 4 — Save locally
Write the output to `output/learn/<topic-slug>.md` (`<topic-slug>` = topic lowercased, spaces → hyphens).
Example: "Gradient Descent" → `output/learn/gradient-descent.md`

### Step 5 — Ask where to save in Notion
Before searching Notion or posting anything, ask the user:

> **Where would you like to save this in Notion?**
> - **A)** Insert into an existing page (I'll search for the best match)
> - **B)** Create a new page inside an existing parent page
> - **C)** Create a standalone private page at workspace root
>
> Or just describe where you want it and I'll figure it out.

Wait for the user's answer before proceeding.

### Step 6 — Ask for Notion approval
After determining the location, show this prompt:

> **Ready to post to Notion.**
> Page title: `[topic name]`
> Location: `[exact Notion location — page name or "workspace root"]`
> Action: `[New page / Insert into existing / New subpage under X]`
> Should I post it? (yes / no / change location)

Wait for the user's explicit response. Only proceed to Step 7 if they say yes.

### Step 7 — Post to Notion (if approved)
Use the `notion` MCP server based on the location the user chose:
- Title: the topic name
- Content: the full markdown from Step 3
- If unauthenticated, tell the user to complete the Notion OAuth flow and retry.

### Step 8 — Report
Tell the user:
- Local file path saved
- Notion page URL (or skipped)
- The 2–3 source URLs used in research

---

## Output Structure

# 📚 [Topic Name]

> **Sources:** [list 2–3 URLs from research]

## 🗺️ Overview
*Visual, infographic-style breakdown — how it actually works under the hood.*

- ASCII diagrams, tables, or structured bullet hierarchies showing how pieces fit together
- Cover: what it is, why it matters, key components, and the core mental model
- Go deep on mechanics — not just "what" but "why this design"
- Dense and scannable — this is a reference, not an essay

Example for "Scaled Dot-Product Attention":
```
         Q (query)   K (key)    V (value)
              │           │          │
              └─────┬─────┘          │
                QKᵀ / √dₖ           │
                    │                │
                 Softmax             │
                    │                │
                    └──── × V ───────┘
                               │
                            Output
```

## 🔍 Real-World Examples
*Concrete examples grounded in practice, sourced from research.*

- 2–3 examples minimum
- At least one runnable Python snippet using real libraries (PyTorch, NumPy, HuggingFace, etc.)
- Reference real systems, papers, or repos (e.g. "This is how the original Transformer paper implements...")
- Include gotchas, non-obvious behaviors, and what trips people up in practice

## 🧠 Quiz
*Deep comprehension check — not surface recall.*

4–5 questions mixing:
- Multiple choice → mark answer inline: `**Answer: B**`
- Short answer → provide model answer directly below

Target: edge cases, common misconceptions, "why not X instead?" reasoning.

## 🛠️ Practice Tasks
*Hands-on exercises — Intermediate → Advanced (skip trivial tasks).*

2–3 tasks, each with:
- A specific, self-contained problem statement
- A **success criterion** so the user knows when they've got it right
- Preference for code, experiments, or paper-reading tasks for ML/AI topics

---

## Notes

- **Research first, always.** Do not skip Step 2. Module quality depends on real sources.
- **Audience:** Peer-level engineer. CS + Data Science degree, ~2 years AI dev experience. No hand-holding.
- **Code:** Python, real libraries. No pseudocode.
- **Diagrams:** ASCII preferred for architectures and flows.
- **Quiz answers:** Always include them — this is self-study, not an exam.
- **Notion approval is required every session** — never post without explicit user confirmation.
- **Do not** simplify, pad, or caveat-hedge. Write at senior-engineer depth.
