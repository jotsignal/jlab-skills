#!/usr/bin/env python3
"""
Jlab Free First-Party & Open-Data Diagnostic CLI (Pure Python 3.9+ stdlib).

Zero API keys, zero pip installs, zero unofficial/fragile third-party scrapers.
Runs transparent first-party checks (robots.txt, llms.txt, sitemap.xml, homepage
JSON-LD/pixels, public Shopify /products.json), queries verified public Jlab-GTM
and Jlab-Answer showcases, searches JotSignal's MIT open datasets, and checks
hosted Remote Streamable HTTP MCP endpoint health.
"""

from __future__ import annotations

import argparse
import collections
import csv
import datetime
import html.parser
import io
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any

USER_AGENT = "JlabSkillsFreeCLI/1.0 (+https://github.com/jotsignal/jlab-skills)"
TIMEOUT_SECS = 15

GTM_SHOWCASE_LIST_URL = "https://api.jlabgtm.com/api/v1/showcase"
GTM_SHOWCASE_DETAIL_URL = "https://api.jlabgtm.com/api/v1/showcase/{slug}"
ANS_SHOWCASE_LIST_URL = "https://jlabanswer.com/api/v1/showcase"
ANS_SHOWCASE_DETAIL_URL = "https://jlabanswer.com/api/v1/showcase/{slug}"

GTM_MCP_URL = "https://api.jlabgtm.com/api/v1/mcp"
ANS_MCP_URL = "https://jlabanswer.com/api/v1/mcp"

GRAVEYARD_CSV_URL = (
    "https://raw.githubusercontent.com/jotsignal/"
    "ai-wrapper-startup-graveyard-2026/main/data/graveyard.csv"
)
CITATIONS_CSV_URL = (
    "https://raw.githubusercontent.com/jotsignal/"
    "ai-search-citation-sources-2026/main/data/ai-citation-sources-ad-intel-geo-dec-2026.csv"
)

AI_CRAWLERS = (
    "OAI-SearchBot",
    "ChatGPT-User",
    "GPTBot",
    "PerplexityBot",
    "ClaudeBot",
    "Google-Extended",
    "Googlebot",
    "Bingbot",
)


def utc_now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def http_fetch(
    url: str,
    *,
    data: bytes | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = TIMEOUT_SECS,
    max_bytes: int = 2_000_000,
) -> dict[str, Any]:
    req_headers = {"User-Agent": USER_AGENT}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=data, headers=req_headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read(max_bytes)
            return {
                "status": "verified",
                "http_status": resp.status,
                "final_url": resp.geturl(),
                "content_type": resp.headers.get("Content-Type", ""),
                "body": raw.decode("utf-8", "replace"),
            }
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            status = "not_found"
        elif exc.code in (401, 403, 429, 451):
            status = "blocked"
        else:
            status = "error"
        return {
            "status": status,
            "http_status": exc.code,
            "final_url": url,
            "error": f"HTTP {exc.code}",
            "body": "",
        }
    except Exception as exc:
        return {
            "status": "error",
            "http_status": None,
            "final_url": url,
            "error": str(exc),
            "body": "",
        }


def normalize_origin(target: str) -> str:
    cleaned = target.strip()
    if not cleaned:
        raise ValueError("Target domain or URL is empty.")
    if not cleaned.startswith(("http://", "https://")):
        cleaned = "https://" + cleaned
    parsed = urllib.parse.urlparse(cleaned)
    if not parsed.netloc:
        raise ValueError(f"Invalid domain or URL: {target}")
    scheme = parsed.scheme if parsed.scheme in ("http", "https") else "https"
    return f"{scheme}://{parsed.netloc}"


def parse_robots_for_bots(robots_text: str) -> dict[str, Any]:
    groups: list[tuple[list[str], list[tuple[str, str]]]] = []
    cur_agents: list[str] = []
    cur_rules: list[tuple[str, str]] = []
    sitemaps: list[str] = []

    for raw_line in robots_text.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, val = [part.strip() for part in line.split(":", 1)]
        low_key = key.lower()
        if low_key == "sitemap":
            if val:
                sitemaps.append(val)
            continue
        if low_key == "user-agent":
            if cur_rules:
                groups.append((cur_agents, cur_rules))
                cur_agents = []
                cur_rules = []
            cur_agents.append(val.lower())
        elif low_key in ("allow", "disallow") and cur_agents:
            cur_rules.append((low_key, val))

    if cur_agents:
        groups.append((cur_agents, cur_rules))

    def eval_bot(bot_name: str) -> str:
        low_bot = bot_name.lower()
        matched_rules: list[tuple[str, str]] = []
        for agents, rules in groups:
            if low_bot in agents:
                matched_rules.extend(rules)
        if not matched_rules:
            for agents, rules in groups:
                if "*" in agents:
                    matched_rules.extend(rules)
        if not matched_rules:
            return "allowed_default"
        # Evaluate root ("/") longest-match precedence
        best_action = "allowed_default"
        best_len = -1
        for action, rule_path in matched_rules:
            if rule_path == "":
                if action == "disallow" and best_len < 0:
                    best_action = "allowed"
                continue
            if rule_path == "/":
                if len(rule_path) > best_len or (len(rule_path) == best_len and action == "allow"):
                    best_len = len(rule_path)
                    best_action = "allowed" if action == "allow" else "disallowed"
        return best_action

    bot_matrix = {bot: eval_bot(bot) for bot in AI_CRAWLERS}
    return {"sitemaps": sitemaps, "crawlers": bot_matrix}


class PageSignalParser(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._in_title = False
        self._title_captured = False
        self._svg_depth = 0
        self._in_h1 = False
        self._in_ld = False
        self._title_parts: list[str] = []
        self._h1_parts: list[str] = []
        self._ld_buf: list[str] = []
        self.meta_description = ""
        self.canonical = ""
        self.h1_list: list[str] = []
        self.json_ld_raw: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        if t == "svg":
            self._svg_depth += 1
        elif t == "title" and self._svg_depth == 0 and not self._title_captured:
            self._in_title = True
        elif t == "h1":
            self._in_h1 = True
            self._h1_parts = []
        elif t == "meta" and attr_map.get("name", "").lower() == "description":
            if not self.meta_description:
                self.meta_description = attr_map.get("content", "").strip()
        elif t == "link" and "canonical" in attr_map.get("rel", "").lower().split():
            if not self.canonical:
                self.canonical = attr_map.get("href", "").strip()
        elif t == "script" and attr_map.get("type", "").lower() == "application/ld+json":
            self._in_ld = True
            self._ld_buf = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "svg" and self._svg_depth > 0:
            self._svg_depth -= 1
        elif t == "title" and self._in_title:
            self._in_title = False
            self._title_captured = True
        elif t == "h1" and self._in_h1:
            self._in_h1 = False
            text = re.sub(r"\s+", " ", "".join(self._h1_parts)).strip()
            if text:
                self.h1_list.append(text)
        elif t == "script" and self._in_ld:
            self._in_ld = False
            raw = "".join(self._ld_buf).strip()
            if raw:
                self.json_ld_raw.append(raw)

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self._title_parts.append(data)
        if self._in_h1:
            self._h1_parts.append(data)
        if self._in_ld:
            self._ld_buf.append(data)

    @property
    def title(self) -> str:
        return re.sub(r"\s+", " ", "".join(self._title_parts)).strip()


def extract_json_ld_types(raw_blocks: list[str]) -> list[str]:
    types: set[str] = set()

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            tval = node.get("@type")
            if isinstance(tval, str):
                types.add(tval)
            elif isinstance(tval, list):
                for item in tval:
                    if isinstance(item, str):
                        types.add(item)
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    for block in raw_blocks:
        try:
            walk(json.loads(block))
        except Exception:
            continue
    return sorted(types)


def detect_marketing_signals(html_text: str) -> dict[str, Any]:
    low = html_text.lower()
    pixels: list[str] = []
    if "connect.facebook.net" in low or "fbq(" in low:
        pixels.append("Meta Pixel")
    if "googletagmanager.com/gtm.js" in low or re.search(r"GTM-[A-Z0-9]{5,}", html_text):
        pixels.append("Google Tag Manager")
    if "googletagmanager.com/gtag/js" in low or re.search(r"G-[A-Z0-9]{6,}", html_text):
        pixels.append("Google Analytics 4")
    if "analytics.tiktok.com" in low or "ttq.load" in low:
        pixels.append("TikTok Pixel")
    if "static.klaviyo.com" in low or "klaviyo" in low:
        pixels.append("Klaviyo")
    if "cdn.shopify.com" in low or "shopify.theme" in low:
        pixels.append("Shopify Storefront")
    gtm_ids = sorted(set(re.findall(r"GTM-[A-Z0-9]{5,}", html_text)))
    return {"detected_signals": pixels, "gtm_containers": gtm_ids}


def inspect_sitemap(origin: str, robots_sitemaps: list[str]) -> dict[str, Any]:
    candidates = list(robots_sitemaps) if robots_sitemaps else [f"{origin}/sitemap.xml"]
    url = candidates[0]
    res = http_fetch(url)
    if res["status"] != "verified":
        return {"status": res["status"], "source_url": url, "http_status": res["http_status"]}
    try:
        root = ET.fromstring(res["body"].strip())
    except Exception as exc:
        return {"status": "error", "source_url": url, "error": f"XML parse error: {exc}"}

    root_tag = root.tag.split("}")[-1].lower()
    locs: list[str] = []
    for elem in root.iter():
        if elem.tag.split("}")[-1].lower() == "loc" and elem.text:
            locs.append(elem.text.strip())

    prefixes: collections.Counter[str] = collections.Counter()
    for loc in locs:
        path = urllib.parse.urlparse(loc).path or "/"
        parts = [p for p in path.split("/") if p]
        seg = f"/{parts[0]}/*" if parts else "/"
        prefixes[seg] += 1

    return {
        "status": "verified",
        "source_url": res["final_url"],
        "sitemap_type": root_tag,
        "entry_count": len(locs),
        "top_prefixes": [{"prefix": k, "count": v} for k, v in prefixes.most_common(8)],
    }


def inspect_shopify_products(origin: str) -> dict[str, Any]:
    url = f"{origin}/products.json?limit=30"
    res = http_fetch(url)
    if res["status"] != "verified":
        return {"status": res["status"], "source_url": url, "http_status": res["http_status"]}
    try:
        payload = json.loads(res["body"])
        products = payload.get("products")
        if not isinstance(products, list):
            return {"status": "not_found", "source_url": url, "note": "Not a public Shopify /products.json feed"}
    except Exception:
        return {"status": "not_found", "source_url": url, "note": "Non-JSON response"}

    prices: list[float] = []
    vendors: set[str] = set()
    for prod in products:
        if not isinstance(prod, dict):
            continue
        if prod.get("vendor"):
            vendors.add(str(prod["vendor"]))
        for var in prod.get("variants") or []:
            try:
                p = float(var.get("price", ""))
                if p > 0:
                    prices.append(p)
            except Exception:
                continue

    out: dict[str, Any] = {
        "status": "verified",
        "source_url": res["final_url"],
        "sampled_products": len(products),
        "vendors": sorted(vendors)[:10],
    }
    if prices:
        prices.sort()
        mid = prices[len(prices) // 2]
        out["price_band"] = {
            "min": round(prices[0], 2),
            "median": round(mid, 2),
            "max": round(prices[-1], 2),
            "priced_variants": len(prices),
        }
    return out


def cmd_inspect_site(args: argparse.Namespace) -> dict[str, Any]:
    origin = normalize_origin(args.target)
    robots_url = f"{origin}/robots.txt"
    llms_url = f"{origin}/llms.txt"

    robots_res = http_fetch(robots_url)
    if robots_res["status"] == "verified":
        robots_parsed = parse_robots_for_bots(robots_res["body"])
        robots_info: dict[str, Any] = {
            "status": "verified",
            "source_url": robots_res["final_url"],
            "sitemaps": robots_parsed["sitemaps"],
            "crawlers": robots_parsed["crawlers"],
        }
    else:
        robots_parsed = {"sitemaps": [], "crawlers": {}}
        robots_info = {
            "status": robots_res["status"],
            "source_url": robots_url,
            "http_status": robots_res["http_status"],
        }

    llms_res = http_fetch(llms_url)
    llms_info: dict[str, Any] = {
        "status": llms_res["status"],
        "source_url": llms_res["final_url"],
        "http_status": llms_res["http_status"],
    }
    if llms_res["status"] == "verified":
        llms_info["bytes"] = len(llms_res["body"].encode("utf-8"))
        first_line = next((ln.strip() for ln in llms_res["body"].splitlines() if ln.strip()), "")
        llms_info["first_line"] = first_line[:160]

    sitemap_info = inspect_sitemap(origin, robots_parsed["sitemaps"])

    home_res = http_fetch(origin)
    if home_res["status"] == "verified":
        parser = PageSignalParser()
        parser.feed(home_res["body"])
        mkt = detect_marketing_signals(home_res["body"])
        home_info: dict[str, Any] = {
            "status": "verified",
            "source_url": home_res["final_url"],
            "title": parser.title,
            "meta_description": parser.meta_description,
            "canonical": parser.canonical,
            "h1_count": len(parser.h1_list),
            "primary_h1": parser.h1_list[0] if parser.h1_list else None,
            "json_ld_types": extract_json_ld_types(parser.json_ld_raw),
            "marketing_signals": mkt["detected_signals"],
            "gtm_containers": mkt["gtm_containers"],
        }
    else:
        home_info = {
            "status": home_res["status"],
            "source_url": origin,
            "http_status": home_res["http_status"],
        }

    shopify_info = inspect_shopify_products(origin)

    return {
        "command": "inspect-site",
        "observed_at": utc_now_iso(),
        "origin": origin,
        "tier": "free_first_party",
        "robots_txt": robots_info,
        "llms_txt": llms_info,
        "sitemap": sitemap_info,
        "homepage": home_info,
        "shopify_products_json": shopify_info,
        "next_free_tools": {
            "ai_visibility_check": "https://jlabgtm.com/tools/ai-visibility-check",
            "meta_ad_longevity": "https://jlabgtm.com/tools/meta-ad-longevity",
        },
    }


def cmd_showcases(args: argparse.Namespace) -> dict[str, Any]:
    url = GTM_SHOWCASE_LIST_URL if args.product == "gtm" else ANS_SHOWCASE_LIST_URL
    res = http_fetch(url)
    if res["status"] != "verified":
        return {"command": "showcases", "product": args.product, "status": res["status"], "source_url": url}
    items = json.loads(res["body"])
    if not isinstance(items, list):
        items = []
    q = (args.query or "").strip().lower()
    if q:
        items = [it for it in items if q in json.dumps(it, ensure_ascii=False).lower()]
    return {
        "command": "showcases",
        "observed_at": utc_now_iso(),
        "product": args.product,
        "status": "verified",
        "source_url": url,
        "total_matched": len(items),
        "items": items[: args.limit],
    }


def cmd_showcase_detail(args: argparse.Namespace) -> dict[str, Any]:
    tmpl = GTM_SHOWCASE_DETAIL_URL if args.product == "gtm" else ANS_SHOWCASE_DETAIL_URL
    url = tmpl.format(slug=urllib.parse.quote(args.slug, safe=""))
    res = http_fetch(url)
    if res["status"] != "verified":
        return {"command": "showcase-detail", "product": args.product, "status": res["status"], "source_url": url}
    payload = json.loads(res["body"])
    web_url = (
        f"https://jlabgtm.com/showcase/{args.slug}"
        if args.product == "gtm"
        else f"https://jlabanswer.com/reports/{args.slug}"
    )
    return {
        "command": "showcase-detail",
        "observed_at": utc_now_iso(),
        "product": args.product,
        "status": "verified",
        "source_url": url,
        "web_url": web_url,
        "data": payload,
    }


def query_csv_dataset(command: str, url: str, repo_url: str, query: str, limit: int) -> dict[str, Any]:
    res = http_fetch(url)
    if res["status"] != "verified":
        return {"command": command, "status": res["status"], "source_url": url, "repo_url": repo_url}
    reader = csv.DictReader(io.StringIO(res["body"]))
    rows = list(reader)
    q = (query or "").strip().lower()
    if q:
        rows = [row for row in rows if q in json.dumps(row, ensure_ascii=False).lower()]
    return {
        "command": command,
        "observed_at": utc_now_iso(),
        "status": "verified",
        "source_url": url,
        "repo_url": repo_url,
        "total_matched": len(rows),
        "rows": rows[:limit],
    }


def cmd_graveyard(args: argparse.Namespace) -> dict[str, Any]:
    return query_csv_dataset(
        "graveyard",
        GRAVEYARD_CSV_URL,
        "https://github.com/jotsignal/ai-wrapper-startup-graveyard-2026",
        args.query,
        args.limit,
    )


def cmd_citations(args: argparse.Namespace) -> dict[str, Any]:
    return query_csv_dataset(
        "citations",
        CITATIONS_CSV_URL,
        "https://github.com/jotsignal/ai-search-citation-sources-2026",
        args.query,
        args.limit,
    )


def cmd_mcp_check(_args: argparse.Namespace) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}).encode("utf-8")
    hdrs = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    for name, url in (("jlab-gtm", GTM_MCP_URL), ("jlab-answer", ANS_MCP_URL)):
        res = http_fetch(url, data=payload, headers=hdrs)
        tools: list[str] = []
        if res["status"] == "verified":
            try:
                parsed = json.loads(res["body"])
                tools = [t.get("name", "") for t in parsed.get("result", {}).get("tools", []) if isinstance(t, dict)]
            except Exception:
                tools = []
        checks.append(
            {
                "server": name,
                "endpoint": url,
                "status": res["status"],
                "http_status": res["http_status"],
                "tools": tools,
            }
        )
    return {"command": "mcp-check", "observed_at": utc_now_iso(), "servers": checks}


def render_human(result: dict[str, Any]) -> str:
    cmd = result.get("command")
    if cmd == "inspect-site":
        lines = [
            f"# First-Party Site & GEO Inspection: {result['origin']}",
            f"Observed at: {result['observed_at']} (Free First-Party Tier)",
            "",
            "## Homepage Signals",
        ]
        hp = result["homepage"]
        if hp["status"] == "verified":
            lines.append(f"- Source: {hp['source_url']}")
            lines.append(f"- Title: {hp['title'] or '(none)'}")
            lines.append(f"- Primary H1 ({hp['h1_count']} total): {hp['primary_h1'] or '(none)'}")
            lines.append(f"- JSON-LD Types: {', '.join(hp['json_ld_types']) or '(none detected)'}")
            lines.append(f"- Marketing/Platform Signals: {', '.join(hp['marketing_signals']) or '(none detected)'}")
        else:
            lines.append(f"- Status: {hp['status']} ({hp.get('http_status')})")

        lines.append("")
        lines.append("## AI Crawler Policy (robots.txt)")
        rb = result["robots_txt"]
        if rb["status"] == "verified":
            lines.append(f"- Source: {rb['source_url']}")
            for bot, policy in rb["crawlers"].items():
                lines.append(f"  - {bot}: {policy}")
        else:
            lines.append(f"- Status: {rb['status']} ({rb.get('http_status')})")

        lines.append("")
        lines.append("## llms.txt & Sitemap")
        lm = result["llms_txt"]
        sm = result["sitemap"]
        lines.append(f"- llms.txt: {lm['status']} ({lm['source_url']})")
        if sm["status"] == "verified":
            top_str = ", ".join(f"{x['prefix']} ({x['count']})" for x in sm["top_prefixes"])
            lines.append(f"- Sitemap: verified, {sm['entry_count']} entries ({sm['source_url']})")
            lines.append(f"- Top URL Prefixes: {top_str or '(none)'}")
        else:
            lines.append(f"- Sitemap: {sm['status']} ({sm['source_url']})")

        lines.append("")
        lines.append("## Public Shopify /products.json Probe")
        sp = result["shopify_products_json"]
        if sp["status"] == "verified":
            lines.append(f"- Source: {sp['source_url']} (sampled {sp['sampled_products']} products)")
            pb = sp.get("price_band")
            if pb:
                lines.append(f"- Price Band: min {pb['min']} / median {pb['median']} / max {pb['max']}")
        else:
            lines.append(f"- Status: {sp['status']} ({sp.get('note') or sp.get('http_status')})")

        lines.append("")
        lines.append("Free interactive web tools (zero login):")
        lines.append(f"- AI Visibility Check: {result['next_free_tools']['ai_visibility_check']}")
        lines.append(f"- Meta Ad Longevity: {result['next_free_tools']['meta_ad_longevity']}")
        return "\n".join(lines)

    if cmd == "showcases":
        lines = [
            f"# Free Verified Showcases ({result['product'].upper()}) — {result.get('total_matched', 0)} matched",
            f"Source: {result['source_url']}",
            "",
        ]
        for item in result.get("items", []):
            slug = item.get("slug", "")
            label = item.get("brand_name") or item.get("title") or slug
            extra = item.get("headline_finding") or item.get("verdict_headline") or ""
            lines.append(f"- `{slug}` — {label}: {extra}")
        return "\n".join(lines)

    if cmd in ("graveyard", "citations"):
        lines = [
            f"# Open Dataset Query ({cmd}) — {result.get('total_matched', 0)} matched",
            f"Dataset Repo: {result['repo_url']}",
            f"Raw CSV: {result['source_url']}",
            "",
        ]
        for row in result.get("rows", []):
            summary = " | ".join(f"{k}={v}" for k, v in list(row.items())[:6] if v)
            lines.append(f"- {summary}")
        return "\n".join(lines)

    if cmd == "mcp-check":
        lines = [f"# Remote Streamable HTTP MCP Health ({result['observed_at']})", ""]
        for s in result["servers"]:
            lines.append(
                f"- {s['server']}: {s['status']} (HTTP {s['http_status']}) · {s['endpoint']} · tools={s['tools']}"
            )
        return "\n".join(lines)

    return json.dumps(result, indent=2, ensure_ascii=False)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        description="Free zero-key first-party site/GEO diagnostics, showcases, and open dataset CLI for Jlab-GTM & Jlab-Answer."
    )
    ap.add_argument("--json", action="store_true", help="Emit structured JSON output")
    sub = ap.add_subparsers(dest="subcommand", required=True)

    p_site = sub.add_parser("inspect-site", help="Run $0 first-party AI-crawler, llms.txt, sitemap, JSON-LD, pixel & Shopify check")
    p_site.add_argument("target", help="Domain or URL (e.g., mejuri.com)")
    p_site.set_defaults(func=cmd_inspect_site)

    p_sc = sub.add_parser("showcases", help="List free verified public showcases (zero API key)")
    p_sc.add_argument("--product", choices=("gtm", "answer"), default="gtm")
    p_sc.add_argument("--query", default="", help="Optional keyword filter")
    p_sc.add_argument("--limit", type=int, default=15)
    p_sc.set_defaults(func=cmd_showcases)

    p_sd = sub.add_parser("showcase-detail", help="Fetch full evidence-linked showcase JSON (zero API key)")
    p_sd.add_argument("--product", choices=("gtm", "answer"), default="gtm")
    p_sd.add_argument("slug", help="Showcase slug")
    p_sd.set_defaults(func=cmd_showcase_detail)

    p_gy = sub.add_parser("graveyard", help="Query MIT AI Wrapper Startup Graveyard 2026 dataset")
    p_gy.add_argument("--query", default="", help="Optional keyword filter")
    p_gy.add_argument("--limit", type=int, default=10)
    p_gy.set_defaults(func=cmd_graveyard)

    p_ct = sub.add_parser("citations", help="Query MIT AI Search Citation Sources 2026 dataset")
    p_ct.add_argument("--query", default="", help="Optional domain or topic filter")
    p_ct.add_argument("--limit", type=int, default=10)
    p_ct.set_defaults(func=cmd_citations)

    p_mcp = sub.add_parser("mcp-check", help="Verify zero-key Remote Streamable HTTP MCP endpoints")
    p_mcp.set_defaults(func=cmd_mcp_check)

    return ap


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    result = args.func(args)
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(render_human(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
