#!/usr/bin/env python3
"""
WANHE Omni-Growth Kit (MIT Open Source)
Zero-dependency Python CLI for:
  1. Multi-Platform Social Spec & Hook Linter (Douyin, Xiaohongshu, TikTok, X, YouTube Shorts, LinkedIn)
  2. 30-Day Cross-Domain Bulk UTM Attribution Link Builder (Markdown / CSV / JSON)

Live Web Workbench (100% browser-local): https://ai.wanhe.info/verticals/growth/
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from urllib.parse import urlencode, urlsplit, urlunsplit, parse_qsl

PLATFORMS = [
    {"id": "douyin", "name": "Douyin", "max_chars": 1000, "max_tags": 5, "ratio": "9:16"},
    {"id": "xiaohongshu", "name": "Xiaohongshu", "max_chars": 1000, "max_tags": 8, "ratio": "3:4"},
    {"id": "tiktok", "name": "TikTok", "max_chars": 2200, "max_tags": 6, "ratio": "9:16"},
    {"id": "x", "name": "X (Twitter)", "max_chars": 280, "max_tags": 2, "ratio": "16:9 / 1:1"},
    {"id": "youtube-shorts", "name": "YouTube Shorts", "max_chars": 100, "max_tags": 3, "ratio": "9:16"},
    {"id": "linkedin", "name": "LinkedIn", "max_chars": 3000, "max_tags": 5, "ratio": "4:5 / 1:1"},
]

DEFAULT_CHANNELS = [
    ("github", "open-source", "readme-top"),
    ("devto", "article", "canonical-footer"),
    ("hashnode", "article", "canonical-footer"),
    ("producthunt", "directory", "launch-cta"),
    ("v2ex", "community", "share-post"),
    ("zhihu", "article", "guide-cta"),
    ("douyin", "short-video", "bio-link"),
    ("xhs", "note", "profile-pin"),
    ("tiktok", "short-video", "bio-cta"),
    ("x", "social-thread", "reply-1"),
]


def lint_caption(text: str) -> dict:
    tags = re.findall(r"#[\w\u4e00-\u9fff-]+", text)
    length = len(text)
    strong_hook = bool(re.search(r"[?？!！\d]", text[:48]))
    results = []
    for p in PLATFORMS:
        char_ok = length <= p["max_chars"]
        tag_ok = len(tags) <= p["max_tags"]
        results.append(
            {
                "platform": p["name"],
                "ratio": p["ratio"],
                "chars": f"{length}/{p['max_chars']}",
                "tags": f"{len(tags)}/{p['max_tags']}",
                "pass": char_ok and tag_ok,
                "issues": (
                    ([] if char_ok else [f"Exceeds max length by {length - p['max_chars']} chars"])
                    + ([] if tag_ok else [f"Too many hashtags ({len(tags)} > {p['max_tags']})"])
                ),
            }
        )
    return {
        "length": length,
        "hashtag_count": len(tags),
        "strong_hook": strong_hook,
        "platforms": results,
    }


def append_utm(url: str, source: str, medium: str, campaign: str, content: str) -> str:
    parts = urlsplit(url)
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    query.update(
        {
            "utm_source": source.lower(),
            "utm_medium": medium.lower(),
            "utm_campaign": re.sub(r"[^a-z0-9-_]+", "-", campaign.strip().lower()).strip("-") or "launch",
            "utm_content": content.lower(),
        }
    )
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


def build_bulk_utms(url: str, campaign: str) -> list[dict]:
    return [
        {
            "source": src,
            "medium": med,
            "content": cnt,
            "url": append_utm(url, src, med, campaign, cnt),
        }
        for src, med, cnt in DEFAULT_CHANNELS
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="growth_kit",
        description="WANHE Omni-Growth Kit — 6-Platform Social Linter & 30-Day Bulk UTM Builder (MIT)",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_lint = sub.add_parser("lint", help="Lint a social post caption across 6 global platforms")
    p_lint.add_argument("text", help="Caption text to validate")
    p_lint.add_argument("--json", action="store_true", help="Output JSON")

    p_utm = sub.add_parser("utm", help="Generate standardized 30-day attribution UTM links for 10 channels")
    p_utm.add_argument("--url", required=True, help="Destination URL")
    p_utm.add_argument("--campaign", default="2026-launch", help="Campaign slug")
    p_utm.add_argument("--format", choices=["markdown", "csv", "json"], default="markdown")

    args = parser.parse_args(argv)
    if args.cmd == "lint":
        report = lint_caption(args.text)
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print(f"Length: {report['length']} chars | Hashtags: {report['hashtag_count']} | Strong Hook: {'YES' if report['strong_hook'] else 'NO'}")
            for r in report["platforms"]:
                mark = "PASS" if r["pass"] else "WARN"
                extra = f" — {'; '.join(r['issues'])}" if r["issues"] else ""
                print(f"  [{mark}] {r['platform']:<15} ({r['ratio']:<10}) chars={r['chars']:<10} tags={r['tags']}{extra}")
        return 0

    rows = build_bulk_utms(args.url, args.campaign)
    if args.format == "json":
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    elif args.format == "csv":
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=["source", "medium", "content", "url"])
        w.writeheader()
        w.writerows(rows)
        print(buf.getvalue().strip())
    else:
        for r in rows:
            print(f"- **{r['source']}** (`{r['medium']}`): {r['url']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
