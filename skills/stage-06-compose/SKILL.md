---
name: stage-06-compose
description: Stage 6 of Viral Shorts Studio. Builds offline HyperFrames 9:16 compositions (HTML/CSS/GSAP/Three.js/D3/Rough.js), runs lint and Gate 2 snapshots, renders on Linux CPU, and applies finishing style grades.
---

# Stage 06 — HyperFrames Composition, Gate 2 & Finishing Grade

1. **Bootstrap composition** from `references/templates/hyperframes-9x16/` into `work/<slug>/composition/`:
   - Root container attributes: `data-width="1080" data-height="1920" data-fps="30" data-duration="<exact_audio_sec>"` (or `720x1280` for rapid drafts).
   - Reference ONLY local vendored scripts (`./vendor/three.min.js`, `d3.min.js`, `topojson-client.min.js`, `rough.js`) and local/system OFL fonts — zero external CDN calls.
   - Follow the active `style-*` skill for physical entrances, transitions, and surfaces.
2. **Gate 2 — Lint & Visual Snapshot Grid:**
   ```bash
   python scripts/compose_hyperframes.py lint work/<slug>/composition
   python scripts/compose_hyperframes.py snapshot work/<slug>/composition \
     --at 0.5,2.0,4.5,7.0,10.5,14.0,18.0,22.0,26.0,30.0,34.0,38.0 \
     -o work/<slug>/audit
   python scripts/qa_decision.py work/<slug>/audit/gate2_sheet.png --gate gate2 --ledger work/<slug>/cost_ledger.json
   ```
   Fix all defects (max 2 iterations) before full render.
3. **Render + Mux Audio:**
   ```bash
   python scripts/compose_hyperframes.py render work/<slug>/composition \
     -o work/<slug>/out_smooth30.mp4 --audio work/<slug>/audio/master_mix.wav
   ```
4. **Apply Finishing Grade (`style_grade.py`):**
   - Look A (`10 fps` CRT) or Look B (`12 fps` Parchment) for `style-documentary-collage`.
   - Look C (`30 fps` clean subtle film finish) for `3d-explainer`, `kinetic-typography`, `data-rankings`, `animated-maps`, `whiteboard-blueprint`, `ai-studio-cgi`.
