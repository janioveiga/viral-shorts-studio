#!/usr/bin/env python3
"""
Stage 06 — HyperFrames Linux CPU Composer & Audio Muxer.
- Enforces HYPERFRAMES_NO_TELEMETRY=1 and ORT_DISABLE_TELEMETRY=1
- Auto-sizes --workers from available RAM/vCPU and passes --no-low-memory-mode
- Supports `lint`, `snapshot` (builds Gate 2 contact sheet), and `render` (+ optional audio mux)
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ffmpeg_safe import run_ffmpeg
from font_utils import load_font


def choose_workers(requested: int | None = None) -> int:
    if requested is not None and requested > 0:
        return requested
    cpus = os.cpu_count() or 2
    ram_gb = 8.0
    try:
        line = [l for l in Path("/proc/meminfo").read_text().splitlines() if l.startswith("MemTotal:")][0]
        ram_gb = int(line.split()[1]) / (1024 * 1024)
    except Exception:
        pass
    if ram_gb <= 4.5:
        return 1
    if ram_gb <= 9.0:
        return min(2, cpus)
    return min(4, cpus)


def hf_env() -> dict[str, str]:
    env = os.environ.copy()
    env["HYPERFRAMES_NO_TELEMETRY"] = "1"
    env["ORT_DISABLE_TELEMETRY"] = "1"
    return env


def run_hf(args: list[str], timeout: int = 360) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        ["npx", "-y", "hyperframes", *args],
        env=hf_env(),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"hyperframes {' '.join(args[:2])} failed ({proc.returncode}):\n{proc.stdout[-800:]}\n{proc.stderr[-800:]}")
    return proc


def cmd_lint(args) -> None:
    proc = run_hf(["lint", str(args.project_dir)], timeout=120)
    print(proc.stdout.strip() or "[compose_hyperframes] lint OK")


def cmd_snapshot(args) -> None:
    proj = Path(args.project_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    snap_dir = out_dir / "snaps"
    snap_dir.mkdir(parents=True, exist_ok=True)

    stamps = args.at
    run_hf(["snapshot", str(proj), "--at", stamps, "--output-dir", str(snap_dir), "--no-end"], timeout=240)
    imgs = sorted(snap_dir.glob("*.png")) + sorted(snap_dir.glob("*.jpg"))
    if not imgs:
        raise RuntimeError(f"No snapshot images created in {snap_dir}")

    cols = min(6, max(1, args.cols))
    rows = (len(imgs) + cols - 1) // cols
    tw, th = 220, 390
    sheet = Image.new("RGB", (cols * tw, rows * (th + 24)), (16, 16, 20))
    dr = ImageDraw.Draw(sheet)
    font = load_font("mono", 14)
    for i, p in enumerate(imgs):
        r, c = divmod(i, cols)
        im = Image.open(p).convert("RGB").resize((tw - 6, th - 6), Image.Resampling.LANCZOS)
        sheet.paste(im, (c * tw + 3, r * (th + 24) + 22))
        dr.text((c * tw + 6, r * (th + 24) + 4), f"#{i + 1:02d} {p.stem}"[:26], font=font, fill=(245, 225, 120))
    sheet_path = out_dir / "gate2_sheet.png"
    sheet.save(sheet_path)
    print(f"[compose_hyperframes] Saved Gate 2 sheet ({len(imgs)} frames) -> {sheet_path}")


def cmd_render(args) -> None:
    proj = Path(args.project_dir)
    out_mp4 = Path(args.output)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    workers = choose_workers(args.workers)

    raw_mp4 = out_mp4.with_suffix(".video_only.mp4") if args.audio else out_mp4
    hf_args = [
        "render",
        str(proj),
        "--output",
        str(raw_mp4),
        "--no-low-memory-mode",
        "--workers",
        str(workers),
    ]
    if args.quality:
        hf_args += ["--quality", args.quality]
    run_hf(hf_args, timeout=args.timeout)

    if args.audio:
        run_ffmpeg([
            "-y",
            "-i", str(raw_mp4),
            "-i", str(args.audio),
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac",
            "-ar", "48000",
            "-b:a", "192k",
            "-shortest",
            "-movflags", "+faststart",
            str(out_mp4),
        ])
        raw_mp4.unlink(missing_ok=True)

    print(f"[compose_hyperframes] Rendered ({workers} workers) -> {out_mp4}")


def main() -> int:
    p = argparse.ArgumentParser(description="HyperFrames Linux CPU Composer")
    sub = p.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("lint")
    p1.add_argument("project_dir")
    p1.set_defaults(func=cmd_lint)

    p2 = sub.add_parser("snapshot")
    p2.add_argument("project_dir")
    p2.add_argument("--at", required=True, help="Comma-separated timestamps in seconds")
    p2.add_argument("-o", "--out-dir", default="audit")
    p2.add_argument("--cols", type=int, default=6)
    p2.set_defaults(func=cmd_snapshot)

    p3 = sub.add_parser("render")
    p3.add_argument("project_dir")
    p3.add_argument("-o", "--output", required=True)
    p3.add_argument("--audio", default=None, help="Optional 48kHz master WAV/AAC to mux")
    p3.add_argument("--workers", type=int, default=None)
    p3.add_argument("--quality", choices=["low", "medium", "high"], default="high")
    p3.add_argument("--timeout", type=int, default=420)
    p3.set_defaults(func=cmd_render)

    args = p.parse_args()
    args.func(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
