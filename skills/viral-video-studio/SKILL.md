---
name: viral-video-studio
description: Master orchestrator for Viral Shorts Studio. Routes end-to-end 9:16 viral short production (research, reverse-engineering, scripting, Gemini API media, HyperFrames/Three.js/FFmpeg editing, 3-Gate QA, delivery) across 7 v1 visual styles.
---

# Viral Video Studio — Master Orchestrator

Coordinate the full 9-stage production pipeline while enforcing Anti-Slop, license compliance, and budget caps.

## Available v1 Styles (Pick Based on Deconstruction or Topic)
1. `style-documentary-collage` — Editorial mixed-media paper/Polaroid/archival collage (Vox / EarnEdits).
2. `style-kinetic-typography` — High-impact kinetic text + active word captions (Hormozi / Tech Explainer).
3. `style-whiteboard-blueprint` — Progressive hand-drawn SVG/rough.js diagrams & technical blueprints.
4. `style-data-rankings` — Animated D3.js bar/scale comparisons & cited data rankings.
5. `style-animated-maps` — Deterministic D3-geo + TopoJSON + Turf.js map storytelling.
6. `style-3d-explainer` — Dark-mode / neon Three.js procedural 3D or CC0 `.glb` object + synchronized HTML HUD (`@mestre.labs` / `@notedropguitar` style).
7. `style-ai-studio-cgi` — Dark studio CGI visual metaphors via Nano Banana 3 + max 1–2 short Omni 1.2 Flash clips (`3s–6s`, `@igao.ia` style).

**Blocked styles:** Ken Burns slideshows, Split-Screen Reddit/gameplay, 100% Omni AI videos.

## Stage Routing
1. **Research (`stage-01-viral-research`):** Scout outliers or ingest reference URLs.
2. **Reverse-Engineer (`stage-02-deconstruct`):** Delegate to `viral-deconstructor` → `deconstruction.json`.
3. **Script & Beat Sheet (`stage-03-script-beatsheet`):** Write `beatsheet.json`, run `scripts/validate_beatsheet.py` (Gate 0), and **pause before spending > USD 1.00**.
4. **Assets (`stage-04-assets`):** Load the chosen `style-*` skill, fetch PD/CC assets or generate Nano Banana 3 RGBA / Three.js scenes, log `rights_manifest.json`, pass **Gate 1**.
5. **Audio (`stage-05-audio`):** Synthesize `gemini-3.8-flash-tts` (`concurrency=1`), align words with `gemini-transcribe-1`, generate `lyria-4`/procedural Foley, mix to `-14 LUFS @ 48 kHz`.
6. **Compose (`stage-06-compose`) & Captions (`stage-07-captions`):** Build HyperFrames 9:16 composition (with vendored local JS/fonts), lint, snapshot, pass **Gate 2**, render MP4 + apply `style_grade.py`.
7. **QA Gates (`stage-08-qa-gates`):** Run `scripts/audit_motion.py`, `scripts/qa_decision.py` (`gemini-decision-2`), and cold-context `video-qa-reviewer` (**Gate 3**).
8. **Delivery (`stage-09-delivery`):** Run `scripts/package_delivery.py` → `dist/<slug>/` with AI disclosure metadata and SHA-256 sums.

## Environment
- Activate venv: `source ~/.local/share/viral-shorts-studio/venv/bin/activate` (or run `scripts/setup_env.sh`).
- API key: loaded automatically from `GEMINI_API_KEY` or `~/.config/viral-shorts-studio/.env`.
