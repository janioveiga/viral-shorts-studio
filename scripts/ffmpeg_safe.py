#!/usr/bin/env python3
"""
Safe FFmpeg / FFprobe subprocess utilities for Linux CPU automation.
Prevents stderr pipe deadlocks, enforces timeouts, and provides clean
JSON probing and broadcast audio telemetry helpers.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any


class FFmpegError(RuntimeError):
    """Raised when ffmpeg/ffprobe fails or times out."""


def run_ffmpeg(
    args: list[str],
    *,
    timeout: int = 180,
    stdin_bytes: bytes | None = None,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    """Run ffmpeg with safe output capture (drains stdout/stderr) and timeout."""
    cmd = ["ffmpeg", "-hide_banner", "-nostdin", *args]
    try:
        proc = subprocess.run(
            cmd,
            input=stdin_bytes.decode("latin1") if stdin_bytes is not None else None,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise FFmpegError(f"FFmpeg timed out after {timeout}s: {' '.join(cmd[:10])}") from exc

    if check and proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or "")[-800:]
        raise FFmpegError(f"FFmpeg exited {proc.returncode}: {tail}")
    return proc


def ffprobe_json(path: Path | str, timeout: int = 30) -> dict[str, Any]:
    """Return parsed ffprobe format + stream metadata."""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as exc:
        raise FFmpegError(f"ffprobe timed out on {path}") from exc
    if proc.returncode != 0:
        raise FFmpegError(f"ffprobe failed on {path}: {proc.stderr[-400:]}")
    return json.loads(proc.stdout)


def measure_loudness(path: Path | str, timeout: int = 60) -> dict[str, float | None]:
    """Measure integrated LUFS, true peak (dBTP), and LRA via ffmpeg loudnorm pass 1."""
    proc = run_ffmpeg(
        [
            "-i",
            str(path),
            "-af",
            "loudnorm=I=-14:TP=-1.0:LRA=11:print_format=json",
            "-f",
            "null",
            "-",
        ],
        timeout=timeout,
        check=False,
    )
    matches = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", proc.stderr, flags=re.DOTALL)
    if not matches:
        return {"input_i": None, "input_tp": None, "input_lra": None, "input_thresh": None}
    raw = json.loads(matches[-1])

    def _f(key: str) -> float | None:
        val = raw.get(key)
        if val in (None, "-inf", "inf", "nan"):
            return None
        try:
            return float(val)
        except ValueError:
            return None

    return {
        "input_i": _f("input_i"),
        "input_tp": _f("input_tp"),
        "input_lra": _f("input_lra"),
        "input_thresh": _f("input_thresh"),
        "target_offset": _f("target_offset"),
    }


def detect_silence(
    path: Path | str,
    *,
    noise_db: float = -42.0,
    min_duration: float = 1.0,
    timeout: int = 60,
) -> list[dict[str, float]]:
    """Detect dead-air silence segments via ffmpeg silencedetect."""
    proc = run_ffmpeg(
        [
            "-i",
            str(path),
            "-af",
            f"silencedetect=noise={noise_db}dB:d={min_duration}",
            "-f",
            "null",
            "-",
        ],
        timeout=timeout,
        check=False,
    )
    events: list[dict[str, float]] = []
    cur_start: float | None = None
    for line in proc.stderr.splitlines():
        m_start = re.search(r"silence_start:\s*([0-9.]+)", line)
        if m_start:
            cur_start = float(m_start.group(1))
        m_end = re.search(r"silence_end:\s*([0-9.]+)\s*\|\s*silence_duration:\s*([0-9.]+)", line)
        if m_end:
            end_t = float(m_end.group(1))
            dur = float(m_end.group(2))
            events.append({"start": cur_start if cur_start is not None else max(0.0, end_t - dur), "end": end_t, "duration": dur})
            cur_start = None
    return events


def detect_scene_cuts(path: Path | str, threshold: float = 12.0, timeout: int = 90) -> list[float]:
    """Detect scene cut timestamps in seconds using ffmpeg scdet filter."""
    proc = run_ffmpeg(
        [
            "-i",
            str(path),
            "-vf",
            f"scdet=t={threshold}",
            "-f",
            "null",
            "-",
        ],
        timeout=timeout,
        check=False,
    )
    cuts: list[float] = []
    for line in proc.stderr.splitlines():
        m = re.search(r"lavfi\.scd\.time:\s*([0-9.]+)", line)
        if m:
            cuts.append(round(float(m.group(1)), 3))
    return cuts


def ensure_all_intra(
    src: Path | str,
    dst: Path | str,
    *,
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
    crf: int = 17,
    keep_audio: bool = False,
) -> Path:
    """Transcode a clip to all-intra (-g 1) yuv420p MP4 for frame-exact HyperFrames seeking."""
    dst_p = Path(dst)
    dst_p.parent.mkdir(parents=True, exist_ok=True)
    vf = f"scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos,crop={width}:{height},fps={fps}"
    args = [
        "-y",
        "-i",
        str(src),
        "-vf",
        vf,
        "-c:v",
        "libx264",
        "-g",
        "1",
        "-crf",
        str(crf),
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
    ]
    if keep_audio:
        args += ["-c:a", "aac", "-ar", "48000", "-b:a", "192k"]
    else:
        args += ["-an"]
    args.append(str(dst_p))
    run_ffmpeg(args)
    return dst_p
