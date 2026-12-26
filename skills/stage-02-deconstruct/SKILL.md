---
name: stage-02-deconstruct
description: Stage 2 of Viral Shorts Studio. Reverse-engineers a viral short video using FFmpeg scene cuts and Gemini static video understanding to produce a structural deconstruction.json mapped to one of the 7 v1 styles.
---

# Stage 02 — Reverse-Engineering & Viral Deconstruction

1. **Isolate context:** Delegate heavy frame/video inspection to the `viral-deconstructor` subagent whenever available.
2. **Run deconstruction:**
   ```bash
   python scripts/deconstruct_video.py <video_mp4_or_youtube_url> \
     -o work/<slug>/deconstruction.json --ledger work/<slug>/cost_ledger.json
   ```
3. **Verify structural blueprint:**
   - Confirm `hook_0_to_2s`, `narrative_turn_sec` (target `10s–13s`), `avg_beat_duration_sec`, and `recommended_v1_style`.
   - Confirm `originality_boundaries` clearly separates reusable pacing/mechanics from copyrighted audio, footage, or script lines.
4. **Never use `agentic` video mode** on short clips; stick to static FPS sampling.
5. **Hand off** `work/<slug>/deconstruction.json` to `stage-03-script-beatsheet`.
