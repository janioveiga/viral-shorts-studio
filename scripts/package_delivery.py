#!/usr/bin/env python3
"""
Stage 09 — Clean Local Delivery Packager.
Bundles master MP4, extracted thumbnail JPG, SRT subtitles, platform metadata + AI disclosure
checklist, rights_manifest.json, cost_ledger.json, and SHA256SUMS.txt into dist/<slug>/.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ffmpeg_safe import ffprobe_json, run_ffmpeg


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def package_delivery(
    slug: str,
    master_mp4: Path,
    out_root: Path,
    *,
    srt_path: Path | None = None,
    rights_path: Path | None = None,
    ledger_path: Path | None = None,
    metadata_in: Path | None = None,
    style: str = "style-documentary-collage",
    title: str = "",
    thumb_sec: float = 1.2,
    ai_disclosure: bool = True,
) -> Path:
    dest = out_root / slug
    dest.mkdir(parents=True, exist_ok=True)

    mp4_dst = dest / f"{slug}.mp4"
    shutil.copy2(master_mp4, mp4_dst)

    thumb_dst = dest / "thumbnail.jpg"
    run_ffmpeg(["-y", "-ss", f"{thumb_sec:.2f}", "-i", str(mp4_dst), "-frames:v", "1", "-q:v", "2", str(thumb_dst)])

    if srt_path and srt_path.exists():
        shutil.copy2(srt_path, dest / f"{slug}.srt")
    if rights_path and rights_path.exists():
        shutil.copy2(rights_path, dest / "rights_manifest.json")
    else:
        (dest / "rights_manifest.json").write_text(json.dumps({"assets": [], "note": "Populate before public upload"}, indent=2), encoding="utf-8")

    if ledger_path and ledger_path.exists():
        shutil.copy2(ledger_path, dest / "cost_ledger.json")

    probe = ffprobe_json(mp4_dst)
    dur_s = round(float(probe.get("format", {}).get("duration") or 0.0), 2)
    meta = json.loads(metadata_in.read_text(encoding="utf-8")) if (metadata_in and metadata_in.exists()) else {}
    meta.update(
        {
            "slug": slug,
            "title": title or meta.get("title") or slug.replace("-", " ").title(),
            "style": style,
            "duration_s": dur_s,
            "packaged_at": datetime.now(timezone.utc).isoformat(),
            "ai_disclosure": {
                "contains_synthetic_media": ai_disclosure,
                "youtube_altered_content_flag": ai_disclosure,
                "tiktok_aigc_label_required": ai_disclosure,
                "instagram_ai_info_label_required": ai_disclosure,
                "c2pa_synthid_preserved": True,
            },
        }
    )
    (dest / "metadata.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    sums = []
    for f in sorted(dest.iterdir()):
        if f.is_file() and f.name != "SHA256SUMS.txt":
            sums.append(f"{sha256_file(f)}  {f.name}")
    (dest / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n", encoding="utf-8")
    print(f"[package_delivery] Packaged {dest} ({len(sums)} files, {dur_s}s)")
    return dest


def main() -> int:
    p = argparse.ArgumentParser(description="Package final short video delivery bundle")
    p.add_argument("slug")
    p.add_argument("master_mp4")
    p.add_argument("-o", "--out-root", default="dist")
    p.add_argument("--srt", default=None)
    p.add_argument("--rights", default=None)
    p.add_argument("--ledger", default=None)
    p.add_argument("--metadata", default=None)
    p.add_argument("--style", default="style-documentary-collage")
    p.add_argument("--title", default="")
    p.add_argument("--thumb-sec", type=float, default=1.2)
    args = p.parse_args()

    package_delivery(
        args.slug,
        Path(args.master_mp4),
        Path(args.out_root),
        srt_path=Path(args.srt) if args.srt else None,
        rights_path=Path(args.rights) if args.rights else None,
        ledger_path=Path(args.ledger) if args.ledger else None,
        metadata_in=Path(args.metadata) if args.metadata else None,
        style=args.style,
        title=args.title,
        thumb_sec=args.thumb_sec,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
