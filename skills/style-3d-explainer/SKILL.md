---
name: style-3d-explainer
description: Visual style v1 #6. Simple stylized 3D explainer shorts using Three.js (procedural geometric metaphors or CC0 .glb objects) + dark-mode neon lighting + synchronized HTML/SVG HUD overlays inside HyperFrames (inspired by @mestre.labs and @notedropguitar).
---

# Style 6 — Simple 3D Explainer (`Three.js + HUD`)

*Inspired by dark-mode 3D educational metaphors (`@mestre.labs`) and synchronized 3D object + HUD explainers (`@notedropguitar`).*

## Two Production Patterns (100% CPU-Renderable via Three.js + HyperFrames)
1. **Geometric Concept World (`@mestre.labs` style):**
   - Dark obsidian void (`#070614`), reflective perspective grid floor (`GridHelper` + fog), stylized geometric 3D primitives/extruded icons (chess pawn, temple pillars, floating stepping tiles, balance beams, glowing portal arches).
   - Emissive neon violet (`#A855F7`), mint highlight (`#5EF2B5`), translucent alabaster (`#F8FAFC`), 3-point soft point lights.
   - Crisp HTML/SVG overlay layer for top hook title, floating pill callouts with thin leader lines (`VOCÊ · 720`), and centered active-word subtitles.
2. **Hero 3D Object + Synchronized HUD (`@notedropguitar` style):**
   - Load a single verified CC0 `.glb` object (instrument, device, engine part, sneaker) on a dark plum/indigo studio backdrop with soft specular lighting.
   - Smooth orbital/dolly camera tracking synced to beat timestamps while an upper/lower HTML/SVG HUD animates live indicators, tabs, callouts, or waveforms in exact sync with audio timestamps.

## Linux CPU WebGL Rules
- Always use vendored `./vendor/three.min.js` (zero CDN).
- Create `THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true })` and expose a deterministic `drawAt(timeSeconds)` function driven by HyperFrames timeline seeking (`data-fps="30"`).
- Keep polygon count light (`< 30k` tris) and avoid expensive raytraced shadows/post-processing stacks so SwiftShader renders rapidly on CPU.
- **SFX:** `neon_hum`, `ui_click`, `whoosh`, `pin`, `chime`, `bass_drop`.
- **Finishing Grade:** `scripts/style_grade.py --look C`.
- **Estimated Gemini Cost (40s):** `USD 0.10–0.20` (zero Omni needed).
