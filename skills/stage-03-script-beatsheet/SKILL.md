---
name: stage-03-script-beatsheet
description: Stage 3 of Viral Shorts Studio. Turns a topic and deconstruction.json into an original PT-BR/EN narration script and JSON beat sheet, enforces Gate 0 validation, and pauses before paid media spend.
---

# Stage 03 — Script, Beat Sheet & Gate 0 Validation

1. **Choose duration target:**
   - YouTube Shorts / Instagram Reels: **30–45s** (~75–115 words in PT-BR, 10–14 visual beats).
   - TikTok Creator Rewards Program (`tiktok_crp`): **62–70s** (~155–180 words, 16–22 beats).
2. **Author `work/<slug>/beatsheet.json`** conforming to `references/schemas/beatsheet.schema.json`:
   - Hook interrupt inside `0.0s–1.5s`; narrative twist/reframe at `10s–13s`; concrete CTA or loop ending.
   - Assign every beat a distinct `surface`, `entrance`, `action_metaphor`, `hero_text` (`<= 6` words), `sfx`, and `transition_out`.
   - Choose one of the 7 allowed v1 styles. Never repeat the same background on adjacent beats unless connected by continuous camera motion.
   - Estimate Gemini spend accurately in `estimated_gemini_usd`.
3. **Run Gate 0 Validator (mandatory):**
   ```bash
   python scripts/validate_beatsheet.py work/<slug>/beatsheet.json
   ```
   Fix all errors until `verdict == "PASS"`.
4. **Pre-Spend Pause:** If `estimated_gemini_usd > 1.00` (or `> 1.50` for `style-ai-studio-cgi`), summarize the beat sheet and cost for user approval before running Stage 04.
