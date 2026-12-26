# Playbook 01 — Linux CPU Production Gotchas (HyperFrames, Three.js & FFmpeg)

## 1. HyperFrames Timeline Contract
Every composition `<div id="root" data-composition-id="..." data-width="1080" data-height="1920" data-fps="30" data-duration="...">` MUST register its GSAP timeline on `window.__timelines`:
```html
<script src="./vendor/gsap.min.js"></script>
<script>
  const tl = gsap.timeline({ paused: true });
  // ... animate DOM, SVG, D3, Rough.js, or Three.js via a state proxy { t: 0 } ...
  window.__timelines = window.__timelines || {};
  window.__timelines["my-comp"] = tl;
</script>
```
- Always run `npx -y hyperframes lint <dir>` and require `0 errors`.
- Always set `HYPERFRAMES_NO_TELEMETRY=1 ORT_DISABLE_TELEMETRY=1`.
- Always pass `--no-low-memory-mode --workers N` (`N=2` for 8 GB RAM, `N=4` for 15+ GB RAM).
- Never use external CDN links inside compositions; reference `./vendor/*.js` and local OFL fonts.

## 2. Deterministic Three.js Seeking on CPU (SwiftShader)
- Instantiate `new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true })`.
- Never use `requestAnimationFrame` loops for animation progress. Instead drive a pure `drawAt(t)` function from GSAP:
  ```js
  const clock = { t: 0 };
  tl.to(clock, { t: DURATION, duration: DURATION, ease: "none", onUpdate: () => drawAt(clock.t) }, 0);
  drawAt(0);
  ```
- Keep geometry lightweight (`< 30k` tris) and avoid heavy shadow maps or post-processing passes on CPU VMs.

## 3. Video Clips Inside HyperFrames
- Re-encode any source MP4 (`archive.org`, `Omni`) to **all-intra (`-g 1`) `yuv420p`** via `scripts/ffmpeg_safe.py` before placing it in a composition so multi-worker seeking is frame-exact.
- Never duplicate `<img src="...">` tags with the same URL inside one composition if it causes resource contention; use CSS `background-image` for mirrored duplicates.

## 4. FFmpeg Safety
- Always call FFmpeg via `scripts/ffmpeg_safe.py` (captures/drains stderr and enforces timeouts) to prevent pipe deadlocks.
- Always finish final MP4 with `-pix_fmt yuv420p -movflags +faststart`.
