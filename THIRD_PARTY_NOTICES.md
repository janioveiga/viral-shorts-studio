# Third-Party Notices and Attribution

`viral-shorts-studio` incorporates adapted code, editorial craft conventions, and
production playbooks from open-source projects. Their licenses and copyright
notices are preserved below.

---

## 1. Documentary Collage Motion Studio (`99phx/documentary-collage-motion`)

- **Source:** https://github.com/99phx/documentary-collage-motion
- **License:** MIT License
- **Copyright:** Copyright (c) 2026 Paul Dantas
- **Derived components in this repository:**
  - `scripts/archive_fetcher.py` (adapted with strict PD/CC license allowlisting and safe FFmpeg stderr draining)
  - `scripts/roto_studio.py` (adapted for Linux CPU with Apache-2.0/MIT models `isnet-general-use`/`u2net_human_seg` and OFL fonts)
  - `scripts/tactile_studio.py` (adapted for Linux OFL fonts and 1080×1920 support)
  - `scripts/synth_foley.py` (upgraded to 48 kHz and extended with UI/data/3D/whiteboard SFX)
  - `scripts/style_grade.py` (adapted with safe FFmpeg pipes and modular looks)
  - `scripts/audit_motion.py` (extended with LUFS/True-Peak, dead-air, 4-frame seam strips, and anti-slideshow 2D FFT check)
  - `skills/style-documentary-collage/SKILL.md` and `references/styles/00-catalog-matrix.md` (7 Physical Entrances, Speed-Blur Seam Law, 3-Gate Visual QA workflow)

```text
MIT License

Copyright (c) 2026 Paul Dantas

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

## 2. Runtime & Ecosystem Dependencies (Installed Separately)

- **HyperFrames** (`heygen-com/hyperframes`) — Apache-2.0 License
- **FFmpeg** — LGPL / GPL (system package)
- **Three.js**, **D3.js**, **d3-geo**, **TopoJSON**, **Turf.js**, **Rough.js** — MIT / ISC / BSD Licenses
- **GSAP** — Standard "No Charge" License (bundled by HyperFrames / GreenSock)
- **Google GenAI SDK (`google-genai`)** — Apache-2.0 License
- **rembg** (`isnet-general-use`, `u2net_human_seg`) — MIT / Apache-2.0 *(note: `bria-rmbg` CC BY-NC 4.0 is explicitly blocked in this plugin)*
- **System / Bundled Fonts** (Inter, Noto, DejaVu, Liberation) — SIL Open Font License (OFL 1.1) / Bitstream Vera / Apache-2.0
