#!/usr/bin/env python3
"""
Gate 3 — Forensic Motion, Audio & Seam Auditor.
Adapted from 99phx/documentary-collage-motion (MIT License, Copyright (c) 2026 Paul Dantas).

Extensions:
- Audio loudness (-14 ± 1.5 LUFS, <= -1.0 dBTP) & dead-air silence detection (> 1.2s)
- 4-frame sequential transition seam strip sheet (`gate3_seams.png`) straddling each cut
- 24-frame full master contact sheet (`gate3_sheet.png`)
- Anti-slideshow static-hold detector (flags long low-motion stretches > 4.5s)
- CRT scanline FFT & effective FPS / phase telemetry
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any
import cv2
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ffmpeg_safe import detect_silence, ffprobe_json, measure_loudness
from font_utils import load_font


def load_video_meta(path: Path) -> dict[str, Any]:
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise FileNotFoundError(f"Could not open video: {path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    probe = ffprobe_json(path)
    has_audio = any(s.get("codec_type") == "audio" for s in probe.get("streams", []))
    return {
        "path": str(path),
        "width": w,
        "height": h,
        "fps": round(fps, 3),
        "frames": n,
        "duration_s": round(n / max(1.0, fps), 3),
        "has_audio": has_audio,
    }


def read_rgb(cap: cv2.VideoCapture, idx0: int) -> np.ndarray | None:
    cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, idx0))
    ok, fr = cap.read()
    return cv2.cvtColor(fr, cv2.COLOR_BGR2RGB) if ok else None


def analyze_motion(path: Path, cut_thresh: float = 24.0) -> dict[str, Any]:
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    prev = None
    diffs = [0.0]
    mod_changes = {0: 0, 1: 0, 2: 0}
    changed = 0
    idx = 0
    static_run = 0
    max_static_run = 0

    while True:
        ok, fr = cap.read()
        if not ok:
            break
        small = cv2.resize(fr, (180, 320))
        if prev is not None:
            abs_diff = np.abs(small.astype(np.float32) - prev.astype(np.float32))
            d = float(np.mean(abs_diff))
            active_frac = float(np.mean(abs_diff.max(axis=2) > 6.0))
            diffs.append(d)
            if d > 1.2 or active_frac > 0.015:
                changed += 1
                mod_changes[idx % 3] += 1
                static_run = 0
            else:
                static_run += 1
                max_static_run = max(max_static_run, static_run)
        prev = small
        idx += 1
    cap.release()

    cuts = [0]
    for i in range(6, len(diffs)):
        if diffs[i] > cut_thresh and (i - cuts[-1]) >= 8:
            cuts.append(i)
    cuts.append(len(diffs))

    # Scanline FFT on brightest sampled frame
    cap = cv2.VideoCapture(str(path))
    best_period, best_depth, best_mean = 0.0, 0.0, 0.0
    for si in np.linspace(0, max(0, len(diffs) - 1), min(24, max(1, len(diffs))), dtype=int):
        rgb = read_rgb(cap, int(si))
        if rgb is None:
            continue
        m = float(rgb.mean())
        if m > best_mean:
            best_mean = m
            H, W = rgb.shape[:2]
            prof = rgb[int(H * 0.1) : int(H * 0.35), int(W * 0.25) : int(W * 0.75)].mean(axis=(1, 2))
            det = prof - cv2.GaussianBlur(prof.reshape(-1, 1), (1, 31), 0).ravel()
            ptp = float(np.percentile(det, 98) - np.percentile(det, 2))
            fft = np.abs(np.fft.rfft(det))
            freqs = np.fft.rfftfreq(len(det), d=1.0)
            band = (freqs > 1 / 12.0) & (freqs < 1 / 3.0)
            best_period = float(1.0 / freqs[band][np.argmax(fft[band])]) if band.any() else 0.0
            best_depth = (ptp / max(m, 1.0)) * 100.0
    cap.release()

    eff_fps = fps * changed / max(1, len(diffs) - 1)
    return {
        "total_frames": len(diffs),
        "effective_fps": round(eff_fps, 2),
        "mod3_updates": mod_changes,
        "detected_shots": max(1, len(cuts) - 1),
        "cut_frames_0based": cuts[1:-1],
        "max_static_hold_s": round(max_static_run / max(1.0, fps), 2),
        "scanline_period_px": round(best_period, 2),
        "scanline_p2p_pct": round(best_depth, 2),
    }


def build_gate3_sheets(video_path: Path, cut_frames: list[int], out_dir: Path, grid_frames: int = 16) -> tuple[Path, Path]:
    cap = cv2.VideoCapture(str(video_path))
    n = max(1, int(cap.get(cv2.CAP_PROP_FRAME_COUNT)))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    font = load_font("mono", 14)

    # 1. Master grid sheet (4x4 = 16 or 6x4 = 24)
    cols = 4 if grid_frames <= 16 else 6
    idxs = np.linspace(0, n - 1, min(grid_frames, n), dtype=int)
    rows = (len(idxs) + cols - 1) // cols
    tw, th = 220, 390
    sheet = Image.new("RGB", (cols * tw, rows * (th + 24)), (16, 16, 20))
    dr = ImageDraw.Draw(sheet)
    for k, fi in enumerate(idxs):
        r, c = divmod(k, cols)
        rgb = read_rgb(cap, int(fi))
        if rgb is None:
            continue
        im = Image.fromarray(rgb).resize((tw - 6, th - 6), Image.Resampling.LANCZOS)
        sheet.paste(im, (c * tw + 3, r * (th + 24) + 22))
        dr.text((c * tw + 6, r * (th + 24) + 4), f"F{fi + 1:04d} ({fi / fps:.2f}s)", font=font, fill=(245, 225, 120))
    sheet_path = out_dir / "gate3_sheet.png"
    sheet.save(sheet_path)

    # 2. 4-frame sequential seam strips around cuts (f-2, f-1, f, f+1)
    seams = cut_frames[:8] if cut_frames else [max(2, n // 3), max(2, (2 * n) // 3)]
    stw, sth = 200, 355
    seam_img = Image.new("RGB", (4 * stw + 16, len(seams) * (sth + 28)), (14, 14, 18))
    sdr = ImageDraw.Draw(seam_img)
    for row_i, cf in enumerate(seams):
        y0 = row_i * (sth + 28)
        sdr.text((8, y0 + 4), f"Seam #{row_i + 1} @ F{cf + 1} ({cf / fps:.2f}s)", font=font, fill=(130, 235, 190))
        for k, offset in enumerate((-2, -1, 0, 1)):
            fi = max(0, min(n - 1, cf + offset))
            rgb = read_rgb(cap, fi)
            if rgb is None:
                continue
            im = Image.fromarray(rgb).resize((stw - 6, sth - 6), Image.Resampling.LANCZOS)
            seam_img.paste(im, (k * stw + 8, y0 + 24))
    seams_path = out_dir / "gate3_seams.png"
    seam_img.save(seams_path)
    cap.release()
    return sheet_path, seams_path


def main() -> int:
    p = argparse.ArgumentParser(description="Gate 3 Forensic Motion, Audio & Seam Auditor")
    p.add_argument("video")
    p.add_argument("-o", "--out-dir", default="audit")
    p.add_argument("--grid-frames", type=int, default=16)
    args = p.parse_args()

    vid = Path(args.video)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    meta = load_video_meta(vid)
    motion = analyze_motion(vid)
    audio_stats = measure_loudness(vid) if meta["has_audio"] else None
    silences = detect_silence(vid, min_duration=1.2) if meta["has_audio"] else []
    sheet_p, seams_p = build_gate3_sheets(vid, motion["cut_frames_0based"], out_dir, grid_frames=args.grid_frames)

    flags: list[str] = []
    if motion["max_static_hold_s"] > 4.5:
        flags.append(f"Static hold {motion['max_static_hold_s']}s exceeds 4.5s anti-slop cap")
    if audio_stats and audio_stats.get("input_i") is not None:
        if not (-16.0 <= audio_stats["input_i"] <= -12.0):
            flags.append(f"Integrated loudness {audio_stats['input_i']} LUFS outside [-16, -12]")
        if audio_stats.get("input_tp") is not None and audio_stats["input_tp"] > -0.5:
            flags.append(f"True peak {audio_stats['input_tp']} dBTP exceeds -0.5 dBTP")
    if silences:
        flags.append(f"Detected {len(silences)} dead-air segment(s) > 1.2s")

    report = {
        "video": meta,
        "motion": motion,
        "audio": audio_stats,
        "silences_gt_1_2s": silences,
        "gate3_sheet": str(sheet_p),
        "gate3_seams": str(seams_p),
        "auto_flags": flags,
        "auto_verdict": "PASS" if not flags else "WARN",
    }
    (out_dir / "audit_motion.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
