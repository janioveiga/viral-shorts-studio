---
name: stage-04-assets
description: Stage 4 of Viral Shorts Studio. Generates Gemini Nano Banana 3 RGBA assets, hybrid short Omni clips (when allowed), archival PD cutouts, tactile props, and passes Gate 1 checkerboard QA with rights_manifest.json.
---

# Stage 04 — Asset Production & Gate 1 QA

1. **Load the active `style-*` skill** before generating any asset.
2. **Route each asset by origin:**
   - **Synthetic props/subjects:** Prefer `gemini-nano-banana-3` (`v1beta`, `background="transparent"`, `mime_type="image/png"`, `2K`) via `scripts/gemini_client.py` so cutouts need zero `rembg`.
   - **Archival / real photography:** Fetch ONLY verified PD/CC0/CC-BY assets via `scripts/archive_fetcher.py`, then cut out with `scripts/roto_studio.py` (`isnet-general-use` or `u2net_human_seg` — **never `bria-rmbg`**).
   - **Tactile paper / Polaroids:** Generate with `scripts/tactile_studio.py` (uses Linux OFL fonts).
   - **3D `.glb` models (`style-3d-explainer`):** Use procedural Three.js geometry first or verified CC0 `.glb` files.
   - **Short AI CGI motion (`style-ai-studio-cgi` only):** Cap `gemini-omni-1.2-flash` to max 1–2 clips of `3s–6s` (`720p` or `1080p`, natural-language image binding).
3. **Record every asset** in `work/<slug>/rights_manifest.json` (schema: `references/schemas/rights_manifest.schema.json`).
4. **Gate 1 (Mandatory):**
   ```bash
   python scripts/tactile_studio.py gate1-sheet work/<slug>/audit/gate1_sheet.png work/<slug>/assets/*.png
   python scripts/qa_decision.py work/<slug>/audit/gate1_sheet.png --gate gate1 --ledger work/<slug>/cost_ledger.json
   ```
   Do not proceed to composition until Gate 1 passes.
