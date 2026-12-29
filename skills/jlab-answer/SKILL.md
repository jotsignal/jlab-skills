---
name: jlab-answer
description: >-
  Real-human community evidence and startup graveyard reality-check workflow
  before building a new software product, feature, or agency offer. Queries free
  curated verified dossiers and the MIT AI Wrapper Startup Graveyard 2026
  dataset first, with optional Remote Streamable HTTP MCP upgrade for live
  multi-platform Reddit, Hacker News, GitHub, X, Product Hunt, YouTube, G2, and
  Hugging Face mining plus an independent Risk & Opportunity Audit.
---

# Jlab-Answer — See More Possibilities (Pre-Build Reality-Check Skill)

Use this skill BEFORE scaffolding a new product, SaaS feature, or workflow when the user asks *"is this worth building?"*, *"has someone already solved this?"*, or *"what do real users actually hate about existing tools?"*

## 1. Free-First & Anti-Sycophancy Contract

Always follow this exact execution order:

1. **Query `$0` verified public sources first** using `scripts/jlab_free.py` (pure Python 3.9+ stdlib, zero API key required):
   - Check the MIT AI Wrapper Startup Graveyard 2026 dataset (`N=27` verified shutdowns with primary postmortem URLs):
     ```bash
     python3 scripts/jlab_free.py graveyard --query "<category-or-keyword>"
     ```
   - Browse curated real-human verified dossiers (zero API key):
     ```bash
     python3 scripts/jlab_free.py showcases --product answer --query "<topic>"
     python3 scripts/jlab_free.py showcase-detail --product answer <slug>
     ```
   - Browse public evidence-linked comparison pages directly at `https://jlabanswer.com/compare` (for example bot-free AI meeting note-takers, GummySearch alternatives, BYOK voice dictation, and startup graveyard postmortems).
2. **Present balanced Risk & Opportunity findings** (never sycophantic validation):
   - Always surface **Core Risks & Dealbreakers** alongside **Unmet Gaps & Opportunities** and concrete **existing live & shut-down cases**.
   - Ground every factual claim with clickable source-platform links (for example `[Reddit](url)`, `[Hacker News](url)`, `[GitHub](url)`, `[Official Pricing](url)`). Never print raw internal exhibit tags in user-facing prose.
   - Surface transparent channel coverage: if a community channel was not queried or returned `unconfigured_l2`, report it explicitly (and share its `manual_verify_url` when available) rather than guessing what users think.
3. **Never silently spend paid credits or push upsells**:
   - Deliver all free graveyard, showcase, and first-party checks completely before mentioning paid live runs.
   - Only call or explain the hosted paid `answer_run` tool when the user explicitly wants a live fresh multi-community reality check for their custom idea, and disclose clearly that Jlab-Answer Cloud is a pay-as-you-go service operated by JotSignal.

## 2. Optional Remote Streamable HTTP MCP (Zero Local Compile)

Endpoint: `https://jlabanswer.com/api/v1/mcp`

Progressive 3-meta-tool workflow:
1. **`answer_catalog`** *(free, zero API key)* — Lists research tracks (`auto`, `business`, `tech`, `knowledge`), modes (`idea_validation`, `problem_check`, `solution_blueprint`), depth tiers, credit costs, and official curated showcases.
2. **`answer_schema`** *(free, zero API key)* — Returns the exact JSON Schema for `answer_run`.
3. **`answer_run`** *(pay-as-you-go credits for live custom runs)* — Executes live multi-community evidence mining across Reddit, Hacker News, GitHub, X, Product Hunt, YouTube, G2, and Hugging Face with live site/pricing verification and an independent Risk & Opportunity Audit:
   - Use `delivery_mode: "full_council_dossier"` for the complete Risk & Opportunity Audit + `possibility_paths` + shareable web dossier link (`https://jlabanswer.com/reports/<share_slug>`).
   - Use `delivery_mode: "evidence_bundle_only"` for lowest-credit raw verified evidence when synthesizing locally.
   - Default `scope: "global_only"` for overseas English markets.

Quick Claude Code setup:
```bash
claude mcp add --transport http jlab-answer https://jlabanswer.com/api/v1/mcp
```

## 3. Hard Guardrails

- Always cite exact primary URLs for every user quote, pricing tier, or shutdown date.
- Never fabricate user complaints, competitor prices, MRR figures, or shutdown claims.
- Always include the returned shareable `report_url` after a live `answer_run` so the user can inspect the interactive source-linked report.
