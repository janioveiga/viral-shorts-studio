#!/usr/bin/env python3
"""
FOLEY SFX SYNTH (48 kHz) — Procedural SFX synthesizer for all 7 Viral Shorts Studio styles.
Adapted from 99phx/documentary-collage-motion (MIT License, Copyright (c) 2026 Paul Dantas),
upgraded to native 48 kHz broadcast rate and extended with kinetic/data/map/whiteboard/3D SFX.

Supported event types:
  Documentary: whoosh, typewriter, shutter, thud, pop, pen, page_flip, zipper, crinkle,
               paper_rip, brass_clank, stamp_slam, marker_slash
  Multi-style: tick, riser, pin, ui_click, chalk, bass_drop, neon_hum, chime
"""

from __future__ import annotations

import argparse
import json
import wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, lfilter

SR = 48000


def bandpass(sig: np.ndarray, low: float, high: float, order: int = 2) -> np.ndarray:
    nyq = SR / 2.0
    b, a = butter(order, [max(20.0, low) / nyq, min(nyq - 500.0, high) / nyq], btype="band")
    return lfilter(b, a, sig)


def lowpass(sig: np.ndarray, cutoff: float, order: int = 2) -> np.ndarray:
    nyq = SR / 2.0
    b, a = butter(order, min(nyq - 500.0, cutoff) / nyq, btype="low")
    return lfilter(b, a, sig)


def add_event(buf: np.ndarray, t_sec: float, sig: np.ndarray, gain: float = 1.0) -> None:
    i0 = int(t_sec * SR)
    i1 = min(len(buf), i0 + len(sig))
    if 0 <= i0 < len(buf) and i1 > i0:
        buf[i0:i1] += sig[: i1 - i0] * gain


def make_whoosh(dur: float = 0.42, f0: float = 180, f1: float = 1500, seed: int = 101) -> np.ndarray:
    n = int(SR * dur)
    t = np.linspace(0, 1, n)
    noise = np.random.default_rng(seed).normal(0, 1, n)
    env = np.maximum(np.sin(np.pi * t), 0.0) ** 1.8
    return (bandpass(noise, f0, f0 * 2.4) * (1.0 - t) + bandpass(noise, f1 * 0.4, f1) * t) * env


def make_typewriter(seed: int = 1) -> np.ndarray:
    n = int(SR * 0.045)
    t = np.linspace(0, 0.045, n)
    burst = np.random.default_rng(seed).normal(0, 1, n) * np.exp(-t * 140.0)
    return bandpass(burst, 1200, 6500) + np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 220.0) * 0.35


def make_thud(dur: float = 0.35, f_start: float = 140, f_end: float = 38, seed: int = 77) -> np.ndarray:
    n = int(SR * dur)
    t = np.linspace(0, dur, n)
    freq = f_end + (f_start - f_end) * np.exp(-t * 18.0)
    body = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 11.0)
    slap = lowpass(np.random.default_rng(seed).normal(0, 1, n), 450) * np.exp(-t * 55.0) * 0.4
    return body + slap


def make_pop(f: float = 500) -> np.ndarray:
    n = int(SR * 0.09)
    t = np.linspace(0, 0.09, n)
    freq = f * (1.0 + 0.65 * np.exp(-t * 60.0))
    return np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 48.0)


def make_pen_scratch(dur: float = 0.36, seed: int = 303) -> np.ndarray:
    n = int(SR * dur)
    t = np.linspace(0, dur, n)
    noise = np.random.default_rng(seed).normal(0, 1, n)
    return bandpass(noise, 2400, 7200) * (0.5 + 0.5 * np.sin(2 * np.pi * 16 * t)) * (np.maximum(np.sin(np.pi * t / dur), 0.0) ** 0.7)


def make_page_flip(dur: float = 0.18, seed: int = 404) -> np.ndarray:
    n = int(SR * dur)
    t = np.linspace(0, dur, n)
    noise = np.random.default_rng(seed).normal(0, 1, n)
    return bandpass(noise, 900, 5200) * np.exp(-((t - dur * 0.35) ** 2) / (2 * (dur * 0.18) ** 2))


def make_zipper(dur: float = 0.45, seed: int = 505) -> np.ndarray:
    n = int(SR * dur)
    t = np.linspace(0, dur, n)
    teeth_rate = 110 + 180 * (t / dur)
    pulse = (np.sin(2 * np.pi * np.cumsum(teeth_rate) / SR) > 0.65).astype(np.float64)
    noise = bandpass(np.random.default_rng(seed).normal(0, 1, n), 2200, 8000)
    return noise * (0.35 + 0.65 * pulse) * (np.maximum(np.sin(np.pi * t / dur), 0.0) ** 0.5)


def make_paper_crinkle(dur: float = 0.48, seed: int = 606) -> np.ndarray:
    n = int(SR * dur)
    t = np.linspace(0, dur, n)
    rng = np.random.default_rng(seed)
    noise = bandpass(rng.normal(0, 1, n), 1400, 7800)
    mod = np.abs(lowpass(rng.normal(0, 1, n), 28))
    return noise * mod * (np.maximum(np.sin(np.pi * t / dur), 0.0) ** 0.6) * 2.2


def make_paper_rip(dur: float = 0.38, seed: int = 707) -> np.ndarray:
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    env = np.minimum(1.0, t / 0.025) * np.exp(-t * 4.5)
    rip_mod = 0.65 + 0.35 * np.sin(2 * np.pi * 42 * t + 3 * np.sin(2 * np.pi * 11 * t))
    raw = np.random.default_rng(seed).normal(0, 1, n) * rip_mod * env
    return bandpass(raw, 900, 5800) * 1.15 + lowpass(raw, 420) * 0.45


def make_brass_clank(dur: float = 0.68, seed: int = 808) -> np.ndarray:
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    ring = np.zeros(n)
    for freq, amp, dec in [(612, 1.0, 7.5), (1294, 0.68, 10.5), (2185, 0.45, 14.0), (3410, 0.25, 19.0)]:
        ring += amp * np.sin(2 * np.pi * freq * t) * np.exp(-t * dec)
    impact = make_thud(min(dur, 0.24), 175, 44, seed=seed)
    out = ring * 0.55
    out[: len(impact)] += impact * 0.95
    rattle = bandpass(np.random.default_rng(seed + 1).normal(0, 1, n), 3400, 8200) * np.exp(-np.maximum(0, t - 0.05) * 10) * (t > 0.04) * 0.22
    return out + rattle


def make_stamp_slam(dur: float = 0.26, seed: int = 909) -> np.ndarray:
    th = make_thud(dur, 185, 40, seed=seed)
    cl = make_typewriter(seed=seed + 1)
    th[: len(cl)] += cl * 0.65
    return th


def make_marker_slash(dur: float = 0.26, seed: int = 950) -> np.ndarray:
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    env = np.maximum(np.sin(np.pi * (t / dur)), 0.0) ** 1.1
    return bandpass(np.random.default_rng(seed).normal(0, 1, n), 1400, 4800) * env


def make_tick(freq: float = 1800.0) -> np.ndarray:
    n = int(SR * 0.025)
    t = np.linspace(0, 0.025, n, endpoint=False)
    return np.sin(2 * np.pi * freq * t) * np.exp(-t * 260.0)


def make_ui_click(freq: float = 1200.0) -> np.ndarray:
    n = int(SR * 0.04)
    t = np.linspace(0, 0.04, n, endpoint=False)
    return (np.sin(2 * np.pi * freq * t) + 0.4 * np.sin(2 * np.pi * (freq * 2.1) * t)) * np.exp(-t * 140.0)


def make_pin(freq: float = 987.77) -> np.ndarray:
    n = int(SR * 0.28)
    t = np.linspace(0, 0.28, n, endpoint=False)
    return (np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * freq * 2.0 * t)) * np.exp(-t * 14.0)


def make_riser(dur: float = 0.85, f0: float = 140.0, f1: float = 1200.0, seed: int = 1100) -> np.ndarray:
    n = int(SR * dur)
    t = np.linspace(0, 1, n, endpoint=False)
    freq = f0 * ((f1 / f0) ** (t ** 1.6))
    tone = np.sin(2 * np.pi * np.cumsum(freq) / SR) * (t ** 2.0) * 0.45
    air = bandpass(np.random.default_rng(seed).normal(0, 1, n), 400, 4200) * (t ** 2.2) * 0.55
    return tone + air


def make_bass_drop(dur: float = 0.75) -> np.ndarray:
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    freq = 36.0 + 95.0 * np.exp(-t * 7.5)
    return np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 3.8)


def make_chalk(dur: float = 0.40, seed: int = 1200) -> np.ndarray:
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    noise = np.random.default_rng(seed).normal(0, 1, n)
    return bandpass(noise, 1800, 5600) * (0.6 + 0.4 * np.sin(2 * np.pi * 24 * t)) * (np.maximum(np.sin(np.pi * t / dur), 0.0) ** 0.8)


def make_chime(freq: float = 659.25) -> np.ndarray:
    n = int(SR * 0.45)
    t = np.linspace(0, 0.45, n, endpoint=False)
    return (
        np.sin(2 * np.pi * freq * t) * np.exp(-t * 8.0)
        + 0.45 * np.sin(2 * np.pi * freq * 1.5 * t) * np.exp(-t * 11.0)
    )


def make_neon_hum(dur: float = 0.6) -> np.ndarray:
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    env = np.maximum(np.sin(np.pi * t / dur), 0.0) ** 0.7
    return (0.5 * np.sin(2 * np.pi * 120 * t) + 0.25 * np.sin(2 * np.pi * 240 * t) + 0.1 * np.sin(2 * np.pi * 360 * t)) * env


BUILDERS = {
    "whoosh": lambda ev, i: make_whoosh(ev.get("dur", 0.42), ev.get("f0", 180), ev.get("f1", 1500), seed=100 + i),
    "typewriter": lambda ev, i: make_typewriter(seed=200 + i),
    "shutter": lambda ev, i: make_typewriter(seed=250 + i),
    "thud": lambda ev, i: make_thud(ev.get("dur", 0.35), seed=300 + i),
    "pop": lambda ev, i: make_pop(ev.get("freq", 500)),
    "pen": lambda ev, i: make_pen_scratch(ev.get("dur", 0.36), seed=400 + i),
    "page_flip": lambda ev, i: make_page_flip(ev.get("dur", 0.18), seed=500 + i),
    "zipper": lambda ev, i: make_zipper(ev.get("dur", 0.45), seed=600 + i),
    "crinkle": lambda ev, i: make_paper_crinkle(ev.get("dur", 0.48), seed=700 + i),
    "paper_rip": lambda ev, i: make_paper_rip(ev.get("dur", 0.38), seed=750 + i),
    "brass_clank": lambda ev, i: make_brass_clank(ev.get("dur", 0.68), seed=800 + i),
    "stamp_slam": lambda ev, i: make_stamp_slam(ev.get("dur", 0.26), seed=850 + i),
    "marker_slash": lambda ev, i: make_marker_slash(ev.get("dur", 0.26), seed=900 + i),
    "tick": lambda ev, i: make_tick(ev.get("freq", 1800.0)),
    "ui_click": lambda ev, i: make_ui_click(ev.get("freq", 1200.0)),
    "pin": lambda ev, i: make_pin(ev.get("freq", 987.77)),
    "riser": lambda ev, i: make_riser(ev.get("dur", 0.85), seed=1100 + i),
    "bass_drop": lambda ev, i: make_bass_drop(ev.get("dur", 0.75)),
    "chalk": lambda ev, i: make_chalk(ev.get("dur", 0.40), seed=1200 + i),
    "chime": lambda ev, i: make_chime(ev.get("freq", 659.25)),
    "neon_hum": lambda ev, i: make_neon_hum(ev.get("dur", 0.60)),
}


def render_cues(cues: dict, out_path: Path) -> Path:
    dur = float(cues.get("duration", 12.0))
    buf = np.zeros(int(SR * dur), dtype=np.float64)

    if cues.get("underscore", False):
        bpm = float(cues.get("bpm", 112.0))
        t_all = np.arange(len(buf)) / SR
        pad = 0.038 * np.sin(2 * np.pi * 73.42 * t_all) + 0.02 * np.sin(2 * np.pi * 110.0 * t_all)
        pad *= np.clip(t_all / 0.5, 0, 1) * np.clip((dur - t_all) / 0.8, 0, 1)
        buf += pad
        notes = [293.66, 349.23, 329.63, 261.63, 293.66, 440.00, 392.00, 329.63]
        beat = 60.0 / bpm
        for b in range(int(dur / beat)):
            tt = np.linspace(0, 0.28, int(SR * 0.28))
            f = notes[b % len(notes)]
            pluck = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 14.0)
            add_event(buf, b * beat, pluck, gain=0.075)

    for i, ev in enumerate(cues.get("events", [])):
        fn = BUILDERS.get(ev.get("type", ""))
        if fn:
            add_event(buf, float(ev["t"]), fn(ev, i), gain=float(ev.get("gain", 0.35)))

    buf = np.nan_to_num(buf, nan=0.0, posinf=0.0, neginf=0.0)
    buf = np.tanh(buf * 1.1)
    peak = float(np.max(np.abs(buf)))
    if peak > 1e-6:
        # Cap to -3 dBTP (~0.707) to leave headroom for voiceover + sidechain mix
        buf = (buf / peak) * 0.707
    pcm = (buf * 32767.0).astype(np.int16)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print(f"[synth_foley] Wrote {out_path} ({dur:.2f}s @ {SR}Hz, {len(cues.get('events', []))} SFX events)")
    return out_path


def main() -> int:
    p = argparse.ArgumentParser(description="Render 48kHz procedural Foley WAV track from a JSON cue sheet")
    p.add_argument("cues_json", help="Path to JSON cue file")
    p.add_argument("output_wav", help="Path to output WAV file")
    args = p.parse_args()
    cues = json.loads(Path(args.cues_json).read_text(encoding="utf-8"))
    render_cues(cues, Path(args.output_wav))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
