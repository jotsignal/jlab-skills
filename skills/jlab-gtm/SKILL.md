---
name: jlab-gtm
description: >-
  First-party competitor storefront, AI-search (GEO) readiness, and GTM evidence
  workflow for Shopify/DTC brands, AI/SaaS teams, and agencies. Runs zero-key
  public site inspections (robots.txt for 7 AI crawlers, llms.txt, sitemap.xml,
  JSON-LD, ad pixels, Shopify /products.json), verified brand showcases, and
  open citation dataset queries first, with optional Remote Streamable HTTP MCP
  upgrade for live ad longevity, 30-day VOC, and multi-engine Share-of-Model audits.
---

# Jlab-GTM — Evidence-First Competitor & GEO Intelligence Skill

Use this skill when the user wants to inspect a competitor's storefront stack, check AI crawler readiness (GEO), analyze Shopify/DTC or AI SaaS GTM positioning, or run an evidence-cited competitive intelligence audit.

## 1. Free-First & Zero-Fabrication Contract

Always follow this exact execution order:

1. **Start with `$0` first-party and public sources** using `scripts/jlab_free.py` (pure Python 3.9+ stdlib, zero API key required):
   - Inspect a live competitor domain's `robots.txt` (7 AI/search crawlers), `/llms.txt`, `/sitemap.xml`, homepage JSON-LD, tracking pixels, and public Shopify `/products.json` price bands:
     ```bash
     python3 scripts/jlab_free.py inspect-site <domain>
     ```
   - Search 25+ verified public flagship showcases (Shopify/DTC, AI/SaaS, Consumer Hardware):
     ```bash
     python3 scripts/jlab_free.py showcases --product gtm --query "<brand-or-category>"
     python3 scripts/jlab_free.py showcase-detail --product gtm <slug>
     ```
   - Query the MIT open dataset of 436 Google-grounded AI search runs & 1,650 domain citations:
     ```bash
     python3 scripts/jlab_free.py citations --query "<domain-or-topic>"
     ```
   - Point users to the free, zero-login browser tools when they want instant interactive checks:
     - AI Visibility Check: `https://jlabgtm.com/tools/ai-visibility-check`
     - Meta Ad Longevity Check: `https://jlabgtm.com/tools/meta-ad-longevity`
2. **Report transparent status scopes** for every signal:
   - Explicitly distinguish `verified`, `blocked`, `not_found`, and `unknown`.
   - Never treat an uninspected or blocked channel as evidence that a competitor has zero ads or zero traffic.
   - Link every factual claim directly to its primary source URL (for example `[robots.txt](https://example.com/robots.txt)` or `[Official Pricing](https://example.com/pricing)`). Never print raw internal exhibit tags in user-facing prose.
3. **Never silently spend paid credits or push upsells**:
   - Deliver all free first-party, showcase, and open-dataset findings completely before mentioning paid options.
   - Only use or explain the paid Remote MCP server if the user explicitly asks for deeper live coverage (active Meta/Google ad longevity archives, Wayback pricing diffs, 30-day multi-platform buyer voice, or live multi-engine ChatGPT/Gemini/Perplexity Share-of-Model audits), and disclose clearly that Jlab-GTM Cloud is a pay-as-you-go service operated by JotSignal.

## 2. Optional Remote Streamable HTTP MCP (Zero Local Compile)

Endpoint: `https://api.jlabgtm.com/api/v1/mcp`

Progressive 3-meta-tool workflow (`<380` tokens schema):
1. **`jgtm_catalog`** *(free, zero API key)* — Lists the 4 workflows (`teardown`, `pulse_voc`, `geo_audit`, `persona_sandbox`), exact credit costs, and free showcase slugs.
2. **`jgtm_schema`** *(free, zero API key)* — Returns the strict JSON Schema for a specific workflow.
3. **`jgtm_run`** *(free for public `showcase_slug`; pay-as-you-go credits for live custom runs)* — Pass `delivery_mode: "evidence_bundle_only"` for lowest credit cost when synthesizing the final brief locally inside your coding agent:
   - `teardown`: 60 credits (`evidence_bundle_only`) / 200 credits (`full_cloud_war_room`)
   - `pulse_voc`: 50 credits / 180 credits
   - `geo_audit`: 70 credits / 220 credits
   - `persona_sandbox`: 80 credits / 260 credits
   - Failed or empty runs automatically refund 0 credits.

Quick Claude Code setup:
```bash
claude mcp add --transport http jlab-gtm https://api.jlabgtm.com/api/v1/mcp
```

## 3. Hard Guardrails

- Do NOT attempt to bypass Cloudflare Turnstile, login walls, or CAPTCHAs on any website or web tool.
- Do NOT fabricate ad spend, ROAS, traffic, pricing, or citation lift percentages. If a figure is not directly observed from a verified primary source, state `Unknown` or `varies`.
- Always cite clickable primary-source URLs and state the observation timestamp.
