#!/usr/bin/env python3
"""
STYLE GRADE (Modular Multi-Style Edition) — Adapted from 99phx/documentary-collage-motion (MIT).
Supports:
  - Look A: 10 fps Editorial Archival CRT (scanlines, subtle RGB shift, halation, 35mm grain)
  - Look B: 12 fps Vintage Parchment Scrapbook (warm sepia-amber grade, corner vignette, grain)
  - Look C: 30 fps Clean Editorial Film Finish (ultra-subtle grain + soft bloom for 3D / Kinetic / Data / Maps)
"""

from __future__ import annotations

import argparse
import math
import subprocess
import sys
from pathlib import Path
import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ffmpeg_safe import ffprobe_json, run_ffmpeg


def build_look_assets(H: int, W: int):
    period = H / 238.0
    y = np.arange(H, dtype=np.float32)[:, None]
    scan_1d = 1.0 - 0.132 * 0.5 * (1.0 + np.sin(2.0 * math.pi * y / period))
    scan_mask = np.repeat(scan_1d[:, :, None], W, axis=1).astype(np.float32)

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W / 2.0) / (W / 2.0)
    ny = (yy - H / 2.0) / (H / 2.0)
    r = np.sqrt(nx * nx + ny * ny)
    r2 = nx * nx + ny * ny
    scale_w = W / 720.0
    shift_mag = (0.55 + 1.15 * np.clip(r, 0.0, 1.25)) * scale_w
    map_r_x = np.clip(xx + shift_mag, 0, W - 1).astype(np.float32)
    map_b_x = np.clip(xx - shift_mag, 0, W - 1).astype(np.float32)

    vig_a = np.clip(1.0 - 0.06 * r2, 0.88, 1.0)[:, :, None].astype(np.float32)
    vig_b = np.clip(1.0 - 0.46 * (r2 ** 1.12), 0.32, 1.0)[:, :, None].astype(np.float32)
    vig_c = np.clip(1.0 - 0.12 * r2, 0.82, 1.0)[:, :, None].astype(np.float32)
    return scan_mask, (map_r_x, map_b_x, yy), vig_a, vig_b, vig_c


def apply_look_a(frame_bgr: np.ndarray, rng: np.random.Generator, scan_mask: np.ndarray, rgb_maps, vig_a: np.ndarray) -> np.ndarray:
    map_r_x, map_b_x, yy = rgb_maps
    f = cv2.GaussianBlur(frame_bgr.astype(np.float32), (0, 0), sigmaX=0.38, sigmaY=0.38)
    b = cv2.remap(f[:, :, 0], map_b_x, yy, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    r = cv2.remap(f[:, :, 2], map_r_x, yy, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    f = np.stack([b, f[:, :, 1], r], axis=2)
    lum = 0.114 * f[:, :, 0] + 0.587 * f[:, :, 1] + 0.299 * f[:, :, 2]
    hi = np.clip((lum - 185.0) / 70.0, 0.0, 1.0)[:, :, None] * f
    f = f + cv2.GaussianBlur(hi, (0, 0), sigmaX=7.0, sigmaY=7.0) * 0.20
    f = f * scan_mask * vig_a
    grain = rng.normal(0, 3.4, f.shape[:2]).astype(np.float32)[:, :, None]
    return np.clip(f + grain, 0, 255).astype(np.uint8)


def apply_look_b(frame_bgr: np.ndarray, rng: np.random.Generator, vig_b: np.ndarray, paper_tex: np.ndarray | None = None) -> np.ndarray:
    f = frame_bgr.astype(np.float32) / 255.0
    gray = (0.114 * f[:, :, 0] + 0.587 * f[:, :, 1] + 0.299 * f[:, :, 2])[:, :, None]
    f = f * 0.78 + gray * 0.22
    gain = np.array([0.83, 0.97, 1.07], dtype=np.float32)[None, None, :]
    lift = np.array([0.015, 0.030, 0.040], dtype=np.float32)[None, None, :]
    f = np.clip((np.clip(f * gain + lift, 0.0, 1.0) - 0.5) * 1.12 + 0.5, 0.0, 1.0)
    if paper_tex is not None:
        f = f * (0.85 + 0.15 * paper_tex)
    f = f * vig_b
    grain = rng.normal(0, 0.012, f.shape[:2]).astype(np.float32)[:, :, None]
    return np.clip((f + grain) * 255.0, 0, 255).astype(np.uint8)


def apply_look_c(frame_bgr: np.ndarray, rng: np.random.Generator, vig_c: np.ndarray) -> np.ndarray:
    f = frame_bgr.astype(np.float32)
    lum = 0.114 * f[:, :, 0] + 0.587 * f[:, :, 1] + 0.299 * f[:, :, 2]
    hi = np.clip((lum - 205.0) / 50.0, 0.0, 1.0)[:, :, None] * f
    f = f + cv2.GaussianBlur(hi, (0, 0), sigmaX=5.0, sigmaY=5.0) * 0.12
    f = f * vig_c
    grain = rng.normal(0, 1.4, f.shape[:2]).astype(np.float32)[:, :, None]
    return np.clip(f + grain, 0, 255).astype(np.uint8)


def grade_video(inp: Path, out: Path, look: str = "A", posterize: bool = True, phase: int = 1, paper_path: Path | None = None) -> Path:
    cap = cv2.VideoCapture(str(inp))
    if not cap.isOpened():
        raise FileNotFoundError(f"Could not open video: {inp}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    scan_mask, rgb_maps, vig_a, vig_b, vig_c = build_look_assets(H, W)
    paper_tex = None
    if paper_path and paper_path.exists():
        pt = cv2.imread(str(paper_path))
        paper_tex = cv2.resize(pt, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0

    out.parent.mkdir(parents=True, exist_ok=True)
    tmp_vid = out.with_suffix(".tmp_graded.mp4")
    cmd = [
        "ffmpeg", "-hide_banner", "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "bgr24", "-r", f"{fps:.6f}",
        "-i", "-",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-maxrate", "4.5M", "-bufsize", "9M", "-preset", "medium", "-movflags", "+faststart",
        str(tmp_vid),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    rng = np.random.default_rng(1337)
    last_held = None
    last_bucket = -1
    idx = 0
    do_post = posterize and look in ("A", "B")
    target_fps = 10.0 if look == "A" else 12.0

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        bucket = int(math.floor(((idx + phase) / fps) * target_fps + 1e-6)) if do_post else idx
        if (not do_post) or (bucket != last_bucket) or (last_held is None):
            if look == "A":
                last_held = apply_look_a(frame, rng, scan_mask, rgb_maps, vig_a)
            elif look == "B":
                last_held = apply_look_b(frame, rng, vig_b, paper_tex)
            else:
                last_held = apply_look_c(frame, rng, vig_c)
            last_bucket = bucket
        proc.stdin.write(last_held.tobytes())
        idx += 1

    cap.release()
    proc.stdin.close()
    stderr_out = proc.stderr.read().decode("utf-8", errors="ignore") if proc.stderr else ""
    rc = proc.wait(timeout=180)
    if rc != 0:
        raise RuntimeError(f"FFmpeg grading failed ({rc}): {stderr_out[-400:]}")

    meta = ffprobe_json(inp)
    has_audio = any(s.get("codec_type") == "audio" for s in meta.get("streams", []))
    if has_audio:
        run_ffmpeg([
            "-y", "-i", str(tmp_vid), "-i", str(inp),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-ar", "48000", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
            str(out),
        ])
        tmp_vid.unlink(missing_ok=True)
    else:
        tmp_vid.replace(out)

    print(f"[style_grade] Graded {idx} frames (look={look}, posterize={do_post}, phase={phase}) -> {out}")
    return out


def main() -> int:
    p = argparse.ArgumentParser(description="Apply Look A (10fps CRT), Look B (12fps Parchment), or Look C (30fps Clean Film)")
    p.add_argument("input")
    p.add_argument("output")
    p.add_argument("--look", choices=["A", "B", "C"], default="A")
    p.add_argument("--no-posterize", action="store_true")
    p.add_argument("--phase", type=int, default=1)
    p.add_argument("--paper", type=str, default=None)
    args = p.parse_args()
    grade_video(Path(args.input), Path(args.output), look=args.look, posterize=not args.no_posterize, phase=args.phase, paper_path=Path(args.paper) if args.paper else None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
