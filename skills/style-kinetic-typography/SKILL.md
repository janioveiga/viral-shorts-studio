---
name: style-kinetic-typography
description: Visual style v1 #2. High-energy kinetic typography and animated active-word captions (Hormozi / Tech Explainer aesthetic) rendered in HyperFrames on Linux CPU at near-zero API cost.
---

# Style 2 — Kinetic Typography 2D (`Hormozi / Tech Explainer`)

## Visual Grammar
- **Canvas & Contrast:** Deep obsidian (`#090B12`) or editorial ivory (`#F7F5F0`), high-contrast Inter Display ExtraBold (`OFL`), max 1–2 electric accent colors (`#5EF2B5`, `#A855F7`, or `#FF4D4D`). Subtle animated dot/grid texture so backgrounds are never dead flat.
- **Typography Rules:** Maximum `4–6` words per frame locked inside the central `70%` safe zone. Active word scales `1.0 -> 1.14` with spring overshoot synced directly to `captions_tracks.json` word timestamps.
- **Pattern Interrupts:** Every `1.5s–2.5s`, flip layout axis (stacked hero word, giant anchor number odometer, split contrast bar, animated SVG highlight underline, or color-inversion punch beat).
- **Motion:** Zero lazy fades; use snappy `power4.out` vertical pops, mask-clip reveals, and subtle camera scale drift (`1.00 -> 1.04`).
- **Reusable Component:** The HTML/CSS active-word caption overlay built here serves as the shared caption layer across all other v1 styles.
- **SFX:** `ui_click`, `pop`, `whoosh`, `riser`, `bass_drop` synced to accent words.
- **Finishing Grade:** `scripts/style_grade.py --look C` (`30 fps` clean subtle grain).
- **Estimated Gemini Cost (40s):** `USD 0.10–0.18` (zero Nano Banana images needed).
