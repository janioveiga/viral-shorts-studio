---
name: stage-07-captions
description: Stage 7 of Viral Shorts Studio. Converts word-level timestamps into active-word animated HTML caption tracks for HyperFrames or ASS karaoke fallback subtitles positioned inside the 70% vertical safe zone.
---

# Stage 07 — Animated Word-Level Captions

1. **Generate caption tracks** from Stage 05 `words.json`:
   ```bash
   python scripts/captions_builder.py work/<slug>/audio/words.json \
     -o work/<slug>/captions --max-words 4 --width 1080 --height 1920
   ```
   Produces `captions_tracks.json` (default for HyperFrames single-pass rendering) and `captions.ass` (FFmpeg fallback).
2. **Enforce safe-zone & legibility rules:**
   - Maximum `4–6` words per chunk; never block the bottom `22%` (TikTok/Reels/Shorts UI bar) or right `14%` (action buttons).
   - Highlight the currently spoken word with the active style's accent color (`#5ef2b5` / `#c084fc` / `#d33224`) and high-contrast outline/shadow.
3. **Single-pass default:** Embed `captions_tracks.json` directly into the HyperFrames HTML composition during Stage 06 so captions render in one pass with zero extra FFmpeg re-encode. Use `captions.ass` only when burning captions onto pre-rendered footage.
