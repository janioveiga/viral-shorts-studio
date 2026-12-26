#!/usr/bin/env python3
"""
Stage 01 — Viral Research & Outlier Scout.
Uses public yt-dlp metadata (--dump-json --flat-playlist) without bypassing anti-bot walls,
or ingests user-supplied reference URLs, computes Outlier Score (views / median views),
and saves opportunities.json.
"""

from __future__ import annotations

import argparse
import json
import statistics
import subprocess
from pathlib import Path
from typing import Any


def fetch_youtube_search(query: str, limit: int = 12) -> list[dict[str, Any]]:
    cmd = [
        "yt-dlp",
        "--dump-json",
        "--flat-playlist",
        "--no-warnings",
        f"ytsearch{limit}:{query} shorts",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=False)
    items: list[dict[str, Any]] = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        views = int(d.get("view_count") or 0)
        dur = d.get("duration")
        items.append(
            {
                "id": d.get("id"),
                "title": d.get("title"),
                "url": d.get("url") or f"https://www.youtube.com/watch?v={d.get('id')}",
                "channel": d.get("channel") or d.get("uploader"),
                "views": views,
                "duration_s": dur,
            }
        )
    view_vals = [x["views"] for x in items if x["views"] > 0]
    med = statistics.median(view_vals) if view_vals else 1.0
    for it in items:
        it["outlier_score"] = round(it["views"] / max(1.0, med), 2)
    items.sort(key=lambda x: x["outlier_score"], reverse=True)
    return items


def ingest_manual_urls(urls: list[str]) -> list[dict[str, Any]]:
    out = []
    for idx, url in enumerate(urls, start=1):
        out.append({"id": f"ref_{idx:02d}", "url": url.strip(), "source": "manual_url"})
    return out


def main() -> int:
    p = argparse.ArgumentParser(description="Viral Shorts Scout (public metadata & manual URL ingest)")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("search", help="Search YouTube Shorts candidates by topic")
    s.add_argument("query")
    s.add_argument("--limit", type=int, default=12)
    s.add_argument("-o", "--output", default="opportunities.json")

    m = sub.add_parser("ingest", help="Record manual viral reference URLs")
    m.add_argument("urls", nargs="+")
    m.add_argument("-o", "--output", default="opportunities.json")

    args = p.parse_args()
    if args.cmd == "search":
        data = {"query": args.query, "items": fetch_youtube_search(args.query, args.limit)}
    else:
        data = {"query": "manual", "items": ingest_manual_urls(args.urls)}

    out_p = Path(args.output)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[viral_scout] Saved {len(data['items'])} opportunities -> {out_p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
