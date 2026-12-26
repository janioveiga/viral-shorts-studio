#!/usr/bin/env python3
"""
Stage 07 — Animated Captions Builder.
Converts `words.json` into:
  1. `captions_tracks.json` (grouped 2–4 word chunks for HyperFrames kinetic caption overlays)
  2. `captions.ass` (karaoke `\\kf` fallback for FFmpeg `ass=` filter, 1080x1920 safe zone)
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def group_words(words: list[dict[str, Any]], max_words: int = 4, max_chars: int = 24) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    cur: list[dict[str, Any]] = []
    cur_len = 0
    for w in words:
        tok = str(w["word"]).strip()
        if not tok:
            continue
        if cur and (len(cur) >= max_words or cur_len + len(tok) + 1 > max_chars):
            chunks.append(
                {
                    "start": cur[0]["start"],
                    "end": cur[-1]["end"],
                    "text": " ".join(x["word"] for x in cur),
                    "words": cur,
                }
            )
            cur = []
            cur_len = 0
        cur.append({"word": tok, "start": float(w["start"]), "end": float(w["end"])})
        cur_len += len(tok) + 1
    if cur:
        chunks.append({"start": cur[0]["start"], "end": cur[-1]["end"], "text": " ".join(x["word"] for x in cur), "words": cur})
    return chunks


def _ass_ts(sec: float) -> str:
    cs = int(round(max(0.0, sec) * 100))
    h, rem = divmod(cs, 360_000)
    m, rem = divmod(rem, 6_000)
    s, cs = divmod(rem, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def build_ass(chunks: list[dict[str, Any]], width: int = 1080, height: int = 1920, accent_bgr: str = "&H00B5F25E") -> str:
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Inter Display,64,{accent_bgr},&H00FFFFFF,&H00120E24,&H80000000,-1,0,0,0,100,100,0,0,1,6,2,2,80,80,360,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    for ch in chunks:
        parts = []
        for w in ch["words"]:
            dur_cs = max(8, int(round((float(w["end"]) - float(w["start"])) * 100)))
            safe_word = str(w["word"]).replace("{", "").replace("}", "")
            parts.append(f"{{\\kf{dur_cs}}}{safe_word}")
        lines.append(f"Dialogue: 0,{_ass_ts(ch['start'])},{_ass_ts(ch['end'])},Default,,0,0,0,,{' '.join(parts)}")
    return "\n".join(lines) + "\n"


def main() -> int:
    p = argparse.ArgumentParser(description="Build HyperFrames caption JSON and ASS karaoke subtitles")
    p.add_argument("words_json")
    p.add_argument("-o", "--out-dir", required=True)
    p.add_argument("--max-words", type=int, default=4)
    p.add_argument("--width", type=int, default=1080)
    p.add_argument("--height", type=int, default=1920)
    args = p.parse_args()

    data = json.loads(Path(args.words_json).read_text(encoding="utf-8"))
    words = data if isinstance(data, list) else data.get("words", [])
    chunks = group_words(words, max_words=args.max_words)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "captions_tracks.json").write_text(json.dumps({"chunks": chunks}, indent=2, ensure_ascii=False), encoding="utf-8")
    (out_dir / "captions.ass").write_text(build_ass(chunks, width=args.width, height=args.height), encoding="utf-8")
    print(f"[captions_builder] Generated {len(chunks)} caption chunks -> {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
