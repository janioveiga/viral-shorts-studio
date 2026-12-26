#!/usr/bin/env python3
"""
PUBLIC-DOMAIN & CC ASSET FETCHER (License-Strict Edition).
Adapted from 99phx/documentary-collage-motion (MIT License, Copyright (c) 2026 Paul Dantas).

Upgrades:
- Strict license allowlist on archive.org (rejects unlabeled items by default!)
- Supports Wikimedia Commons (PD/CC0/CC-BY) search
- Safe FFmpeg stderr draining via ffmpeg_safe.py
- Outputs rights_manifest.json entries ready for audit
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote
import requests
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ffmpeg_safe import run_ffmpeg

SEARCH_URL = "https://archive.org/advancedsearch.php"
META_URL = "https://archive.org/metadata/{identifier}"
DL_URL = "https://archive.org/download/{identifier}/{filename}"
WIKI_API = "https://commons.wikimedia.org/w/api.php"
HEADERS = {"User-Agent": "ViralShortsStudio/1.0 (https://github.com/janioveiga/viral-shorts-studio)"}

APPROVED_LICENSE_RE = re.compile(
    r"(publicdomain|creativecommons\.org/publicdomain|creativecommons\.org/licenses/by/|cc0|pdm)",
    re.IGNORECASE,
)
BLOCKED_LICENSE_RE = re.compile(r"(by-nc|by-sa|nc-|nd-|sa/|noncommercial|sharealike|all rights reserved)", re.IGNORECASE)


def is_license_approved(license_str: str | None) -> bool:
    if not license_str:
        return False
    if BLOCKED_LICENSE_RE.search(license_str):
        return False
    return bool(APPROVED_LICENSE_RE.search(license_str))


def search_archive(query: str, mediatype: str | None = None, rows: int = 12, strict_pd: bool = True) -> list[dict]:
    parts = [f"({query})"]
    if mediatype:
        parts.append(f"mediatype:{mediatype}")
    if strict_pd:
        parts.append("(licenseurl:*publicdomain* OR licenseurl:*cc0* OR licenseurl:*licenses/by/*)")
    params = {
        "q": " AND ".join(parts),
        "fl[]": ["identifier", "title", "mediatype", "date", "downloads", "licenseurl"],
        "sort[]": "downloads desc",
        "rows": rows,
        "page": 1,
        "output": "json",
    }
    r = requests.get(SEARCH_URL, params=params, headers=HEADERS, timeout=25)
    r.raise_for_status()
    docs = r.json().get("response", {}).get("docs", [])
    if strict_pd:
        docs = [d for d in docs if is_license_approved(str(d.get("licenseurl", "")))]
    return docs


def search_wikimedia(query: str, limit: int = 8) -> list[dict]:
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": f"filetype:bitmap {query}",
        "gsrnamespace": 6,
        "gsrlimit": limit,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata|size",
    }
    r = requests.get(WIKI_API, params=params, headers=HEADERS, timeout=25)
    r.raise_for_status()
    pages = r.json().get("query", {}).get("pages", {})
    out = []
    for p in pages.values():
        infos = p.get("imageinfo") or []
        if not infos:
            continue
        info = infos[0]
        meta = info.get("extmetadata") or {}
        lic = (meta.get("LicenseShortName") or {}).get("value", "")
        lic_url = (meta.get("LicenseUrl") or {}).get("value", "")
        combined = f"{lic} {lic_url}"
        if not (re.search(r"public domain|cc0|cc by", combined, re.I) and not BLOCKED_LICENSE_RE.search(combined)):
            continue
        out.append(
            {
                "title": p.get("title"),
                "url": info.get("url"),
                "width": info.get("width"),
                "height": info.get("height"),
                "license": lic,
                "license_url": lic_url,
                "artist": (meta.get("Artist") or {}).get("value", "")[:120],
            }
        )
    return out


def verify_item_license(identifier: str) -> dict:
    r = requests.get(META_URL.format(identifier=identifier), headers=HEADERS, timeout=25)
    r.raise_for_status()
    data = r.json()
    meta = data.get("metadata") or {}
    lic = str(meta.get("licenseurl") or "")
    if not is_license_approved(lic):
        raise ValueError(
            f"Archive item '{identifier}' rejected by license allowlist (licenseurl='{lic}'). "
            "Only explicit Public Domain / CC0 / CC-BY items are allowed."
        )
    return {"metadata": meta, "files": data.get("files", []), "licenseurl": lic}


def resolve_download_url(identifier: str, filename: str) -> str:
    url = DL_URL.format(identifier=identifier, filename=quote(filename))
    r = requests.head(url, headers=HEADERS, allow_redirects=True, timeout=20)
    r.raise_for_status()
    return r.url


def download_best_file(identifier: str, out_path: Path, kind: str = "image", max_mb: float = 40.0) -> dict | None:
    item = verify_item_license(identifier)
    files = item["files"]
    candidates = []
    for f in files:
        name = f.get("name", "")
        low = name.lower()
        size = int(f.get("size", 0) or 0)
        if size == 0 or size > max_mb * 1024 * 1024:
            continue
        if kind == "image" and low.endswith((".jpg", ".jpeg", ".png")) and "_thumb" not in low and "__ia_thumb" not in low:
            candidates.append((size, name))
        elif kind == "video" and low.endswith(".mp4"):
            candidates.append((size, name))

    if not candidates:
        return None

    candidates.sort(key=lambda x: x[0], reverse=(kind == "image"))
    chosen = candidates[0][1]
    url = DL_URL.format(identifier=identifier, filename=quote(chosen))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(url, headers=HEADERS, stream=True, timeout=60) as resp:
        resp.raise_for_status()
        with open(out_path, "wb") as fp:
            for chunk in resp.iter_content(chunk_size=65536):
                fp.write(chunk)
    return {
        "identifier": identifier,
        "filename": chosen,
        "source_url": url,
        "license": item["licenseurl"],
        "saved": str(out_path),
        "bytes": out_path.stat().st_size,
    }


def extract_clip_9x16(
    identifier: str,
    filename: str,
    start: str,
    duration: float,
    out_path: Path,
    *,
    width: int = 1080,
    height: int = 1920,
    crop_x: float | None = None,
    crop_scale: float = 1.0,
    bw: bool = False,
    sat: float = 1.05,
    contrast: float = 1.08,
    fps: int = 30,
) -> dict:
    item = verify_item_license(identifier)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    resolved = resolve_download_url(identifier, filename)

    h_expr = f"ih*{crop_scale:.3f}"
    w_expr = f"({h_expr})*9/16"
    x_expr = f"(iw-{w_expr})/2" if crop_x is None else f"iw*{crop_x:.3f}"
    y_expr = f"(ih-{h_expr})/2"
    vf_parts = [f"crop={w_expr}:{h_expr}:{x_expr}:{y_expr}", f"scale={width}:{height}:flags=lanczos"]
    if bw:
        vf_parts.extend(["hue=s=0", f"eq=contrast={contrast:.2f}"])
    else:
        vf_parts.append(f"eq=saturation={sat:.2f}:contrast={contrast:.2f}")
    vf_parts.append(f"fps={fps}")

    run_ffmpeg([
        "-y", "-ss", start, "-t", f"{duration:.3f}", "-i", resolved,
        "-an", "-vf", ",".join(vf_parts),
        "-c:v", "libx264", "-g", "1", "-crf", "16", "-pix_fmt", "yuv420p",
        str(out_path),
    ])
    return {
        "saved": str(out_path),
        "bytes": out_path.stat().st_size,
        "all_intra": True,
        "license": item["licenseurl"],
        "source_url": DL_URL.format(identifier=identifier, filename=quote(filename)),
    }


def main() -> int:
    p = argparse.ArgumentParser(description="License-strict PD/CC asset fetcher (archive.org + Wikimedia Commons)")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("--type", choices=["image", "movies", "texts", "audio"], default=None)
    s.add_argument("--rows", type=int, default=10)

    w = sub.add_parser("wikimedia")
    w.add_argument("query")
    w.add_argument("--limit", type=int, default=8)

    d = sub.add_parser("download")
    d.add_argument("identifier")
    d.add_argument("output")
    d.add_argument("--kind", choices=["image", "video"], default="image")
    d.add_argument("--max-mb", type=float, default=35.0)

    cl = sub.add_parser("clip")
    cl.add_argument("identifier")
    cl.add_argument("filename")
    cl.add_argument("--start", required=True)
    cl.add_argument("--duration", type=float, required=True)
    cl.add_argument("-o", "--output", required=True)
    cl.add_argument("--width", type=int, default=1080)
    cl.add_argument("--height", type=int, default=1920)
    cl.add_argument("--bw", action="store_true")

    args = p.parse_args()
    if args.cmd == "search":
        print(json.dumps(search_archive(args.query, args.type, args.rows), indent=2, ensure_ascii=False))
    elif args.cmd == "wikimedia":
        print(json.dumps(search_wikimedia(args.query, args.limit), indent=2, ensure_ascii=False))
    elif args.cmd == "download":
        print(json.dumps(download_best_file(args.identifier, Path(args.output), args.kind, args.max_mb), indent=2, ensure_ascii=False))
    elif args.cmd == "clip":
        print(json.dumps(extract_clip_9x16(args.identifier, args.filename, args.start, args.duration, Path(args.output), width=args.width, height=args.height, bw=args.bw), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
