# Jlab Skills — Zero-Compile Agent Skills & Free First-Party Diagnostics

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](scripts/jlab_free.py)
[![MCP: Streamable HTTP](https://img.shields.io/badge/MCP-Streamable%20HTTP-1D4ED8.svg)](https://jlabgtm.com/developers)

Open-source **Agent Skills**, a **zero-dependency Python diagnostic CLI**, and **zero-install Remote Streamable HTTP MCP** configurations for **[Jlab-GTM](https://jlabgtm.com)** and **[Jlab-Answer](https://jlabanswer.com)** (built by [JotSignal](https://jotsignal.com)).

Designed for **Claude Code, Codex, Cursor, Windsurf, and Antigravity** agents that need source-verified market, competitor, and AI-search (GEO) evidence instead of ungrounded guesses or brittle unofficial scrapers.

---

## Why This Repo Exists

Most "free multi-platform scraping skills" chain unofficial mirrors and fragile scrapers that silently fail on HTTP 429/403 blocks or rely on non-commercial archives. `jlab-skills` takes a stricter, transparent two-tier approach:

1. **Free First-Party & Open-Data Tier (`$0`, zero API key, zero compile)** — `scripts/jlab_free.py` uses pure Python 3.9+ standard library (`urllib`, zero `pip` installs) to run:
   - **Live first-party storefront & AI-search readiness checks** (`robots.txt` for 7 AI/search crawlers, `/llms.txt`, `/sitemap.xml`, homepage JSON-LD `@type` inventory, tracking pixel fingerprints, and public Shopify `/products.json` price bands).
   - **25+ free verified brand showcases** from `api.jlabgtm.com/api/v1/showcase` (Shopify/DTC, AI/SaaS, Consumer Hardware).
   - **Curated real-human validation dossiers** from `jlabanswer.com/api/v1/showcase`.
   - **Two MIT open datasets** published under [`github.com/jotsignal`](https://github.com/jotsignal):
     - [`ai-wrapper-startup-graveyard-2026`](https://github.com/jotsignal/ai-wrapper-startup-graveyard-2026) (27 verified startup shutdowns with primary postmortem links)
     - [`ai-search-citation-sources-2026`](https://github.com/jotsignal/ai-search-citation-sources-2026) (436 Google-grounded AI search runs, 1,650 domain citations across 425 domains)
   - **Free zero-login web diagnostic tools**:
     - [AI Visibility Check](https://jlabgtm.com/tools/ai-visibility-check)
     - [Meta Ad Longevity Check](https://jlabgtm.com/tools/meta-ad-longevity)
2. **Optional On-Demand Cloud Tier (Remote Streamable HTTP MCP, pay-as-you-go credits)** — When you need live paid ad longevity archives, 30-day verbatim Reddit/HN/GitHub/X/G2 buyer voice, live competitor pricing verification, or multi-engine ChatGPT/Gemini/Perplexity Share-of-Model audits, connect directly to our hosted Streamable HTTP MCP servers with zero local compilation.

> **Transparency & Anti-Shilling Contract:** Both bundled skills deliver free first-party and public dataset findings first, explicitly label every unavailable check as `blocked`, `not_found`, or `unknown`, never silently spend credits, and disclose that Jlab-GTM and Jlab-Answer are commercial cloud services operated by JotSignal.

---

## Quick Start (1 Command, Zero Compile)

### 1. Install the Agent Skills

```bash
npx skills add jotsignal/jlab-skills
```

Or clone directly into your project/agent workspace:

```bash
git clone https://github.com/jotsignal/jlab-skills.git
cd jlab-skills
```

### 2. Run Free Zero-Key Diagnostics Immediately

```bash
# Audit any brand's AI crawler access, llms.txt, sitemap, JSON-LD, pixels & Shopify price band ($0)
python3 scripts/jlab_free.py inspect-site mejuri.com

# Browse 25+ free verified Jlab-GTM competitor showcases ($0)
python3 scripts/jlab_free.py showcases --product gtm --query shopify

# Read full evidence-linked showcase details ($0)
python3 scripts/jlab_free.py showcase-detail --product gtm ecoflow-energy-dtc

# Browse free curated Jlab-Answer reality-check dossiers ($0)
python3 scripts/jlab_free.py showcases --product answer

# Search the MIT AI Wrapper Startup Graveyard 2026 dataset ($0)
python3 scripts/jlab_free.py graveyard --query gummysearch

# Search the MIT AI Search Citation Sources 2026 dataset ($0)
python3 scripts/jlab_free.py citations --query youtube

# Verify both hosted Remote MCP endpoints are reachable without an API key ($0)
python3 scripts/jlab_free.py mcp-check
```

Pass `--json` to any command for machine-readable structured output.

---

## Zero-Install Remote MCP Setup

Both servers implement **Streamable HTTP MCP** with progressive 3-meta-tool schemas (`<400` tokens total) so your agent avoids context bloat. Catalog, schema, and showcase endpoints work with **zero API key**; custom live jobs require a funded Bearer token (`Authorization: Bearer <key>`).

### Claude Code

```bash
# Jlab-GTM (Competitor Ads, Shopify Stacks, 30d VOC & AI Search GEO)
claude mcp add --transport http jlab-gtm https://api.jlabgtm.com/api/v1/mcp

# Jlab-Answer (Real-Human Idea Validation, Graveyard Scan & Risk & Opportunity Audit)
claude mcp add --transport http jlab-answer https://jlabanswer.com/api/v1/mcp
```

With an optional API key for live custom runs:

```bash
claude mcp add --transport http jlab-gtm https://api.jlabgtm.com/api/v1/mcp \
  --header "Authorization: Bearer ${JGTM_API_KEY}"

claude mcp add --transport http jlab-answer https://jlabanswer.com/api/v1/mcp \
  --header "Authorization: Bearer ${JLAB_ANSWER_API_KEY}"
```

Ready-to-paste config files for **Cursor / Windsurf** ([`examples/claude-code-mcp.json`](examples/claude-code-mcp.json)) and **Codex** ([`examples/codex-mcp.toml`](examples/codex-mcp.toml)) are included in this repo.

---

## Free vs. Paid Credits (Exact Scope)

| Capability | Free Tier (`$0`, No Key) | Hosted Cloud MCP (Pay-As-You-Go Credits) |
|---|---|---|
| First-party `robots.txt` / `llms.txt` / `sitemap.xml` / JSON-LD / pixel / Shopify `/products.json` scan | Included (`scripts/jlab_free.py inspect-site`) | Included + Wayback diffs & longitudinal snapshots |
| Verified Flagship Showcases (25+ GTM brands, curated Answer dossiers) | Included (`showcases` / `showcase-detail`) | Included |
| Open Datasets (`ai-wrapper-startup-graveyard-2026`, `ai-search-citation-sources-2026`) | Included (`graveyard` / `citations`) | Included |
| Web Micro-Tools ([AI Visibility Check](https://jlabgtm.com/tools/ai-visibility-check), [Meta Ad Longevity](https://jlabgtm.com/tools/meta-ad-longevity)) | Included in browser (rate-limited, no login) | API/MCP multi-engine Share-of-Model audits |
| Live custom competitor teardown / 30-day multi-platform VOC / multi-engine GEO audit | Not included | Pay-as-you-go non-expiring credits (starter pack `$9.9` = 1,000 credits; failed or empty runs auto-refund 0 credits) |
| Live custom idea reality check across Reddit, HN, GitHub, X, Product Hunt, YouTube, G2 & Hugging Face | Not included | Pay-as-you-go credits via `answer_run` (full Risk & Opportunity Audit or low-cost `evidence_bundle_only`) |

---

## Included Skills

| Skill | Path | Best For |
|---|---|---|
| **`jlab-gtm`** | [`skills/jlab-gtm/SKILL.md`](skills/jlab-gtm/SKILL.md) | Competitor Meta/Google ad longevity, Shopify storefront stacks, 30-day buyer voice, and AI search (GEO) visibility audits |
| **`jlab-answer`** | [`skills/jlab-answer/SKILL.md`](skills/jlab-answer/SKILL.md) | Pre-build startup idea validation, finding live & shut-down competitors, verbatim community complaints, and Risk & Opportunity Audits |

---

## Repository Verification

Run the built-in deterministic check suite before opening a PR or publishing:

```bash
python3 scripts/verify_repo.py
# Add --live to verify all referenced public URLs and endpoints return HTTP 200
python3 scripts/verify_repo.py --live
```

---

## Links & Attribution

- Parent Organization: [JotSignal](https://jotsignal.com) (`support@jotsignal.com`)
- Jlab-GTM: [jlabgtm.com](https://jlabgtm.com) · [Developer & MCP Docs](https://jlabgtm.com/developers)
- Jlab-Answer: [jlabanswer.com](https://jlabanswer.com) · [Public Comparisons](https://jlabanswer.com/compare)
- Open Datasets: [`ai-wrapper-startup-graveyard-2026`](https://github.com/jotsignal/ai-wrapper-startup-graveyard-2026) · [`ai-search-citation-sources-2026`](https://github.com/jotsignal/ai-search-citation-sources-2026)
- License: [MIT](LICENSE)
