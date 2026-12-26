#!/usr/bin/env python3
"""
Stage 02 — Reverse-Engineering & Viral Video Deconstruction.
Combines FFmpeg scene-cut detection (`scdet`) with Gemini (`gemini-helium`) static video
understanding (`2 fps` full video + `4 fps` hook 0–5s; never uses unstable `agentic` mode)
to produce a structured `deconstruction.json` mapped to one of the 7 allowed v1 styles.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ffmpeg_safe import detect_scene_cuts, ffprobe_json
from gemini_client import CostLedger, make_client, wait_file_active

ALLOWED_STYLES = [
    "style-documentary-collage",
    "style-kinetic-typography",
    "style-whiteboard-blueprint",
    "style-data-rankings",
    "style-animated-maps",
    "style-3d-explainer",
    "style-ai-studio-cgi",
]

DECONSTRUCTION_SCHEMA = {
    "type": "object",
    "properties": {
        "hook_0_to_2s": {"type": "string"},
        "narrative_turn_sec": {"type": "number"},
        "avg_beat_duration_sec": {"type": "number"},
        "recommended_v1_style": {"type": "string", "enum": ALLOWED_STYLES},
        "style_rationale": {"type": "string"},
        "visual_grammar": {
            "type": "object",
            "properties": {
                "palette": {"type": "array", "items": {"type": "string"}},
                "typography": {"type": "string"},
                "camera_and_motion": {"type": "string"},
                "transitions": {"type": "array", "items": {"type": "string"}},
                "sfx_cues": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["palette", "typography", "camera_and_motion", "transitions", "sfx_cues"],
        },
        "beats": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "t_start": {"type": "number"},
                    "t_end": {"type": "number"},
                    "role": {"type": "string"},
                    "visual_device": {"type": "string"},
                    "on_screen_text_pattern": {"type": "string"},
                    "transition_out": {"type": "string"},
                },
                "required": ["t_start", "t_end", "role", "visual_device", "transition_out"],
            },
        },
        "originality_boundaries": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "hook_0_to_2s",
        "narrative_turn_sec",
        "avg_beat_duration_sec",
        "recommended_v1_style",
        "style_rationale",
        "visual_grammar",
        "beats",
        "originality_boundaries",
    ],
}


def deconstruct(
    source: str,
    output_path: Path,
    *,
    model: str = "gemini-helium",
    ledger_path: Path | None = None,
) -> dict[str, Any]:
    client = make_client(beta=False, timeout_ms=240_000)
    ledger = CostLedger(ledger_path) if ledger_path else None

    is_url = source.startswith(("http://", "https://"))
    ffmpeg_cuts: list[float] = []
    duration_s: float | None = None

    if is_url:
        video_part: dict[str, Any] = {"type": "video", "uri": source}
    else:
        p = Path(source)
        if not p.exists():
            raise FileNotFoundError(f"Video not found: {p}")
        meta = ffprobe_json(p)
        duration_s = float(meta.get("format", {}).get("duration") or 0.0)
        ffmpeg_cuts = detect_scene_cuts(p)
        uploaded = client.files.upload(file=str(p))
        uploaded = wait_file_active(client, uploaded)
        video_part = {"type": "video", "uri": uploaded.uri, "mime_type": uploaded.mime_type or "video/mp4"}

    prompt = (
        "Reverse-engineer the editing grammar, pacing, hook mechanics, transitions, typography, "
        "and audio/SFX rhythm of this short vertical video. DO NOT transcribe copyrighted script lines "
        "verbatim for copying — extract structural patterns only so we can create an original video. "
        f"FFmpeg detected scene cuts (sec): {ffmpeg_cuts[:40]}. "
        f"Map the structure to the closest allowed style in: {', '.join(ALLOWED_STYLES)}. "
        "Return strict JSON matching the provided schema."
    )

    interaction = client.interactions.create(
        model=model,
        input=[video_part, {"type": "text", "text": prompt}],
        response_format=DECONSTRUCTION_SCHEMA,
    )
    raw = (interaction.output_text or "").strip()
    if raw.startswith("```"):
        raw = raw.strip("`").removeprefix("json").strip()
    parsed = json.loads(raw)
    result = {
        "source": source,
        "duration_s": duration_s,
        "ffmpeg_scene_cuts_s": ffmpeg_cuts,
        "analysis": parsed,
    }

    if ledger:
        usage = getattr(interaction, "usage", None)
        in_tok = int(getattr(usage, "total_input_tokens", 0) or 0)
        out_tok = int(getattr(usage, "total_output_tokens", 0) or 0)
        est = (in_tok / 1_000_000) * 0.15 + (out_tok / 1_000_000) * 0.60
        ledger.record(stage="deconstruct", model=model, estimated_usd=est, units={"in": in_tok, "out": out_tok})

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[deconstruct_video] Saved blueprint -> {output_path} (recommended: {parsed.get('recommended_v1_style')})")
    return result


def main() -> int:
    p = argparse.ArgumentParser(description="Reverse-engineer a viral short into deconstruction.json")
    p.add_argument("source", help="Local MP4 file path or public YouTube URL")
    p.add_argument("-o", "--output", default="deconstruction.json")
    p.add_argument("--model", default="gemini-helium")
    p.add_argument("--ledger", default=None)
    args = p.parse_args()
    deconstruct(args.source, Path(args.output), model=args.model, ledger_path=Path(args.ledger) if args.ledger else None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
