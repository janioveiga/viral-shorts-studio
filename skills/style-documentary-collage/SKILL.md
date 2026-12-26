---
name: style-documentary-collage
description: Visual style v1 #1 (MVP). Editorial mixed-media documentary collage (Vox / EarnEdits aesthetic, adapted from 99phx/documentary-collage-motion MIT) with tactile paper surfaces, 7 physical entrances, Speed-Blur Seam Law, and 10fps CRT / 12fps Parchment grading.
---

# Style 1 — Documentary Collage (`Vox / EarnEdits`)

*Adapted from `99phx/documentary-collage-motion` (MIT License, Copyright (c) 2026 Paul Dantas) for Linux CPU + Gemini API.*

## Visual Grammar
- **Surfaces:** Never flat CSS colors. Use `scripts/tactile_studio.py broadsheet-swaps`, aged linen, accounting ledgers, Polaroids, or real PD archival footage (`scripts/archive_fetcher.py`).
- **Palette:** Warm newsprint (`#CBBE9F`), charcoal ink (`#1B1B1B`), editorial crimson (`#D33224`), antique brass (`#C99E4E`).
- **Cadence:** `10–14` distinct beats per `30–40s` (`1.6s–2.6s` per beat). Hero screen text `1–3` punchy words (`font-variant-numeric: lining-nums tabular-nums`).
- **7 Physical Entrances (ban default fade-ins):**
  1. `Rise Snap` (`y: +480 -> 0`, `power4.out`)
  2. `Heavy Drop + Rebound + 3f #cam Shake` (`y: -760 -> 0`, `power3.in`)
  3. `3D Perspective Toss` (`perspective: 1050px, rotateY: ±65deg`, `power4.out`)
  4. `Brush / Mask Clip-Path Reveal` (`clip-path: inset(0 100% 0 0) -> inset(0 0% 0 0)`)
  5. `Hand-Follow-Path` (SVG stroke reveal + pen nib tracking)
  6. `Stop-Motion Background Swap` (`steps(1)` hard-cutting 4 broadsheet sheets every `0.4s`)
  7. `Instant Stamp Pop` (`scale: 1.7 -> 1.0`, `back.out(1.8)`)
- **Speed-Blur Seam Law:** Pair outgoing accelerating exit (`blur(0->14px)`, `0.22s`) with matching incoming deceleration (`blur(14px->0)`, `0.25s`).
- **Assets:** Prefer `gemini-nano-banana-3` (`background="transparent"`) for isolated synthetic props and `scripts/roto_studio.py` (`isnet-general-use`, `torn-paper` / `split25d`) for PD archival photos.
- **SFX:** `paper_rip`, `crinkle`, `stamp_slam`, `brass_clank`, `pen`, `shutter`, `whoosh`.
- **Finishing Grade:** `scripts/style_grade.py --look A --phase 1` (`10 fps` CRT) or `--look B` (`12 fps` Parchment).
