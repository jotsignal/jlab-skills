#!/usr/bin/env python3
"""
Deterministic sanitization, hygiene, and optional live endpoint verifier
for jotsignal/jlab-skills. Pure Python 3.9+ stdlib.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent

CJK_RE = re.compile(r"[\u3000-\u303f\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff00-\uffef]")
FORBIDDEN_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("private_github_handle", re.compile(r"Aces-jackie", re.IGNORECASE)),
    ("local_mac_path", re.compile(r"/Users/|file://")),
    ("retired_red_blue_naming", re.compile(r"\b(Red[- ]?Team|Blue[- ]?Team|Red vs\.? Blue)\b", re.IGNORECASE)),
    ("credit_abbreviation_cr", re.compile(r"\b\d+\s*cr\b")),
    ("internal_exhibit_code", re.compile(r"\[E\d{3,4}\]")),
]

REQUIRED_FILES = [
    "LICENSE",
    "README.md",
    "skills/jlab-gtm/SKILL.md",
    "skills/jlab-gtm/scripts/jlab_free.py",
    "skills/jlab-answer/SKILL.md",
    "skills/jlab-answer/scripts/jlab_free.py",
    "scripts/jlab_free.py",
    "scripts/verify_repo.py",
    "examples/claude-code-mcp.json",
    "examples/codex-mcp.toml",
]

LIVE_URLS = [
    "https://jotsignal.com/",
    "https://jlabgtm.com/developers",
    "https://jlabgtm.com/tools/ai-visibility-check",
    "https://jlabgtm.com/tools/meta-ad-longevity",
    "https://api.jlabgtm.com/api/v1/showcase",
    "https://jlabanswer.com/compare",
    "https://jlabanswer.com/api/v1/showcase",
    "https://github.com/jotsignal/ai-wrapper-startup-graveyard-2026",
    "https://github.com/jotsignal/ai-search-citation-sources-2026",
]


def iter_repo_files() -> list[pathlib.Path]:
    out: list[pathlib.Path] = []
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file():
            continue
        if ".git" in p.parts or "__pycache__" in p.parts:
            continue
        if p.name == "publish-jlab-skills.sh":
            # Local publisher script is excluded from public git commits
            continue
        out.append(p)
    return out


def check_required_files() -> list[str]:
    errs: list[str] = []
    for rel in REQUIRED_FILES:
        if not (ROOT / rel).is_file():
            errs.append(f"Missing required file: {rel}")
    return errs


def check_hygiene() -> list[str]:
    errs: list[str] = []
    for p in iter_repo_files():
        rel = p.relative_to(ROOT).as_posix()
        text = p.read_text(encoding="utf-8")
        cjk_hits = CJK_RE.findall(text)
        if cjk_hits:
            errs.append(f"{rel}: found {len(cjk_hits)} CJK characters")
        if rel == "scripts/verify_repo.py":
            # Skip scanning forbidden regex literals inside the verifier itself
            continue
        for label, pat in FORBIDDEN_PATTERNS:
            m = pat.search(text)
            if m:
                errs.append(f"{rel}: matched forbidden pattern {label} ({m.group(0)!r})")
    return errs


def check_skill_frontmatter() -> list[str]:
    errs: list[str] = []
    for rel in ("skills/jlab-gtm/SKILL.md", "skills/jlab-answer/SKILL.md"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        if not text.startswith("---\n"):
            errs.append(f"{rel}: missing YAML frontmatter start")
            continue
        parts = text.split("---\n", 2)
        if len(parts) < 3:
            errs.append(f"{rel}: unclosed YAML frontmatter")
            continue
        fm = parts[1]
        if "name:" not in fm or "description:" not in fm:
            errs.append(f"{rel}: frontmatter missing name or description")
    return errs


def check_json_examples() -> list[str]:
    errs: list[str] = []
    cfg_path = ROOT / "examples/claude-code-mcp.json"
    try:
        data = json.loads(cfg_path.read_text(encoding="utf-8"))
        servers = data.get("mcpServers", {})
        if "jlab-gtm" not in servers or "jlab-answer" not in servers:
            errs.append("examples/claude-code-mcp.json missing jlab-gtm or jlab-answer")
    except Exception as exc:
        errs.append(f"examples/claude-code-mcp.json invalid JSON: {exc}")
    return errs


def check_unit_tests() -> list[str]:
    errs: list[str] = []
    sys.path.insert(0, str(ROOT / "scripts"))
    import jlab_free  # noqa: PLC0415

    # 1. robots.txt parser unit check
    sample_robots = "\n".join(
        [
            "User-agent: *",
            "Allow: /",
            "User-agent: GPTBot",
            "Disallow: /",
            "Sitemap: https://example.com/sitemap.xml",
        ]
    )
    parsed = jlab_free.parse_robots_for_bots(sample_robots)
    if parsed["crawlers"]["GPTBot"] != "disallowed":
        errs.append("robots parser failed to detect GPTBot disallow")
    if parsed["crawlers"]["OAI-SearchBot"] != "allowed":
        errs.append("robots parser failed to inherit wildcard Allow for OAI-SearchBot")
    if parsed["sitemaps"] != ["https://example.com/sitemap.xml"]:
        errs.append("robots parser failed to extract Sitemap URL")

    # 2. SVG <title> must not pollute document <title>
    sample_html = (
        "<html><head><title>Acme Store</title></head>"
        "<body><svg><title>CaretIcon</title></svg><h1>Hero</h1></body></html>"
    )
    parser = jlab_free.PageSignalParser()
    parser.feed(sample_html)
    if parser.title != "Acme Store":
        errs.append(f"HTML parser polluted title with SVG title: {parser.title!r}")

    # 3. Bundled skill scripts stay byte-identical to root scripts/jlab_free.py
    root_script = (ROOT / "scripts/jlab_free.py").read_bytes()
    for rel in ("skills/jlab-gtm/scripts/jlab_free.py", "skills/jlab-answer/scripts/jlab_free.py"):
        if (ROOT / rel).read_bytes() != root_script:
            errs.append(f"{rel} differs from scripts/jlab_free.py")

    # 4. CLI --help exits 0
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts/jlab_free.py"), "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        errs.append(f"jlab_free.py --help failed: {proc.stderr}")
    return errs


def check_live_endpoints() -> list[str]:
    errs: list[str] = []
    for url in LIVE_URLS:
        req = urllib.request.Request(url, headers={"User-Agent": "JlabSkillsVerifier/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                if resp.status != 200:
                    errs.append(f"Live URL {url} returned HTTP {resp.status}")
        except Exception as exc:
            errs.append(f"Live URL {url} failed: {exc}")
    return errs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Verify jotsignal/jlab-skills hygiene and tests")
    ap.add_argument("--live", action="store_true", help="Also verify live HTTP 200 endpoints")
    args = ap.parse_args(argv)

    errors: list[str] = []
    errors.extend(check_required_files())
    errors.extend(check_hygiene())
    errors.extend(check_skill_frontmatter())
    errors.extend(check_json_examples())
    errors.extend(check_unit_tests())
    if args.live:
        errors.extend(check_live_endpoints())

    if errors:
        print("VERIFICATION FAILED:")
        for err in errors:
            print(f"  - {err}")
        return 1

    mode = "offline + live" if args.live else "offline"
    print(f"VERIFICATION PASSED ({mode}): {len(iter_repo_files())} files audited, 0 errors.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
