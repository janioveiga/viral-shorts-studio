---
name: style-whiteboard-blueprint
description: Visual style v1 #3. Progressive hand-drawn explainer diagrams using Rough.js SVG stroke-draw and technical blueprint or warm whiteboard surfaces on Linux CPU.
---

# Style 3 — Whiteboard & Technical Blueprint

## Visual Grammar
- **Two Modes:**
  - *Blueprint:* Deep navy drafting paper (`#0B1E33`), crisp white/cyan grid lines, chalk-white ink (`#E6F1FF`), electric cyan accent (`#38BDF8`), amber callouts (`#FBBF24`).
  - *Whiteboard:* Warm matte paper (`#FAF7F2`), dark graphite ink (`#1F2937`), crimson highlight (`#DC2626`), cobalt accent (`#2563EB`).
- **Drawing Engine:** Local vendored `rough.js` + SVG `stroke-dasharray` / `stroke-dashoffset` animated smoothly in HyperFrames so every box, arrow, diagram, and equation physically draws itself in sync with the narrator.
- **Cadence:** Build concepts additively over `3–4` linked beats (`1.8s–2.5s` each), then pan/zoom the camera across the infinite canvas (`#stage`) to the next visual cluster.
- **Optional Math Module:** For dense calculus/geometry animations, render an alpha/clean clip with `ManimCE` (`cairo` 2D) and drop it into HyperFrames.
- **SFX:** `chalk`, `pen`, `marker_slash`, `ui_click`, `whoosh`.
- **Finishing Grade:** `scripts/style_grade.py --look C` (`30 fps` clean film texture).
- **Estimated Gemini Cost (40s):** `USD 0.11–0.19`.
