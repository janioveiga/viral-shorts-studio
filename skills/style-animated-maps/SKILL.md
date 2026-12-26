---
name: style-animated-maps
description: Visual style v1 #5. Deterministic geographic storytelling and geopolitical/economic explainers using D3-geo + TopoJSON + Turf.js inside HyperFrames (zero hallucinated borders).
---

# Style 5 — Animated Maps (`D3-geo + TopoJSON`)

## Visual Grammar
- **Why Code Over AI Video:** Generative video models hallucinate borders and distort coastlines. Use vendored `d3.min.js` + `topojson-client.min.js` + clean SVG projections (`geoNaturalEarth1`, `geoMercator`, or `geoOrthographic` clipped smoothly) inside HyperFrames on Linux CPU (no heavy WebGL MapLibre tiles required).
- **Cartographic Clarity:**
  - Palette: Deep slate ocean (`#0A1628`), matte landmass (`#1E293B`), highlighted target territory (`#EF4444` or `#38BDF8`), clean hairline borders (`0.8px`).
  - Labels: Strictly horizontal, crisp sans-serif (`Inter Display`), zero cheap neon outer glows, always show scale/year/source legend inside safe margins.
- **Motion Devices:** Smooth camera zoom/pan across SVG `viewBox`, animated geodesic flight/trade arcs (`stroke-dashoffset`), pulsing location pins, and split comparison insets.
- **SFX:** `pin`, `whoosh`, `tick`, `chime`, `riser`.
- **Finishing Grade:** `scripts/style_grade.py --look C` (`30 fps`).
- **Estimated Gemini Cost (40s):** `USD 0.11–0.19`.
