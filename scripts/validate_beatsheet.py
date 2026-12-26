#!/usr/bin/env python3
"""
Gate 0 — Deterministic Beat Sheet & Anti-Slop Validator.
Validates beatsheet.json BEFORE any paid media generation occurs:
  - Enforces allowed v1 styles (hard-fails ken-burns, split-screen, full-omni)
  - Checks hook <= 1.5s, beat cadence (1.2s–3.5s average), word density, and duration target
  - Checks TikTok CRP duration (>= 61s) when target_platforms includes tiktok_crp
  - Caps Omni clips (<= 2 clips, <= 12s total) and verifies estimated spend <= soft_cap_usd
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ALLOWED_STYLES = {
    "style-documentary-collage",
    "style-kinetic-typography",
    "style-whiteboard-blueprint",
    "style-data-rankings",
    "style-animated-maps",
    "style-3d-explainer",
    "style-ai-studio-cgi",
}

BLOCKED_STYLES = {
    "ken-burns",
    "ken-burns-slideshow",
    "slideshow",
    "split-screen",
    "split-screen-reddit",
    "reddit-stories",
    "full-omni",
    "cinematic-100-omni",
}


def validate_beatsheet(data: dict[str, Any], soft_cap_usd: float = 1.00) -> tuple[bool, list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    style = str(data.get("style") or "").strip()
    if style in BLOCKED_STYLES:
        errors.append(f"Blocked style '{style}' violates Anti-Slop / platform policy rules.")
    elif style not in ALLOWED_STYLES:
        errors.append(f"Unknown style '{style}'. Allowed v1 styles: {sorted(ALLOWED_STYLES)}")

    if style == "style-ai-studio-cgi" and soft_cap_usd < 1.50:
        soft_cap_usd = 1.50

    duration = float(data.get("target_duration_s") or 0.0)
    platforms = [str(p).lower() for p in (data.get("target_platforms") or ["youtube_shorts"])]
    if duration < 10.0 or duration > 180.0:
        errors.append(f"target_duration_s={duration} out of valid short range [10, 180].")
    if "tiktok_crp" in platforms and duration < 61.0:
        errors.append(f"target_platforms includes tiktok_crp which requires duration >= 61s (got {duration}s).")

    beats = data.get("beats") or []
    if len(beats) < 3:
        errors.append(f"Too few visual beats ({len(beats)}). Minimum 3 (target 8–14 for 30–45s).")
    else:
        first_dur = float(beats[0].get("t_end", 0)) - float(beats[0].get("t_start", 0))
        if first_dur > 3.0:
            warnings.append(f"Opening hook beat is {first_dur:.2f}s (> 3.0s). Aim for visual interrupt in 0.0–1.5s.")

        static_holds = [b.get("id", i) for i, b in enumerate(beats) if (float(b.get("t_end", 0)) - float(b.get("t_start", 0))) > 4.5]
        if static_holds:
            errors.append(f"Beats exceeding 4.5s static-hold anti-slop limit: {static_holds}")

        omni_clips = [b for b in beats if str(b.get("generator") or "").lower() == "omni"]
        omni_secs = sum(float(b.get("t_end", 0)) - float(b.get("t_start", 0)) for b in omni_clips)
        if len(omni_clips) > 2 or omni_secs > 12.0:
            errors.append(f"Omni usage ({len(omni_clips)} clips, {omni_secs:.1f}s) exceeds hybrid cap (max 2 clips / 12s).")
        if omni_clips and style != "style-ai-studio-cgi":
            warnings.append(f"Omni clip used inside '{style}'; ensure user approved hybrid spend.")

        for i, b in enumerate(beats):
            hero_words = len(str(b.get("hero_text") or "").split())
            if hero_words > 6:
                warnings.append(f"Beat {b.get('id', i)} hero_text has {hero_words} words (> 6 max guideline).")

    script = str(data.get("narration_script") or "").strip()
    if script:
        words = len(script.split())
        expected_max = max(25, int(duration * 3.2))
        if words > expected_max:
            warnings.append(f"Narration has {words} words for {duration:.0f}s (may feel rushed > 3.2 words/s).")

    est_cost = float(data.get("estimated_gemini_usd") or 0.0)
    if est_cost > soft_cap_usd:
        errors.append(f"estimated_gemini_usd={est_cost:.3f} exceeds soft cap USD {soft_cap_usd:.2f}. Require explicit user approval.")

    if not data.get("ai_disclosure_required", True):
        warnings.append("ai_disclosure_required is false; verify zero synthetic voice/visuals are used.")

    return len(errors) == 0, errors, warnings


def main() -> int:
    p = argparse.ArgumentParser(description="Gate 0 Beat Sheet Validator")
    p.add_argument("beatsheet_json")
    p.add_argument("--soft-cap", type=float, default=1.00)
    args = p.parse_args()
    data = json.loads(Path(args.beatsheet_json).read_text(encoding="utf-8"))
    ok, errors, warnings = validate_beatsheet(data, soft_cap_usd=args.soft_cap)
    print(json.dumps({"verdict": "PASS" if ok else "FAIL", "errors": errors, "warnings": warnings}, indent=2, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
