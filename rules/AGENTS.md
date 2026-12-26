# Viral Shorts Studio — Permanent Guardrails

These rules apply whenever `viral-shorts-studio` is active for creating, reverse-engineering, scripting, producing, editing, or auditing 9:16 vertical short videos.

## 1. Anti-Slide-Slop & Platform Survival Law
- **ZERO Slide Slop:** Never produce PowerPoint/SaaS card slides disguised as video (no `border-left` callouts, no multi-sentence text walls, no 5–7s static holds, no default `opacity: 0 -> 1` fade-ins).
- **Blocked Styles (Hard Fail):** Never generate **Ken Burns / static image slideshows**, **Split-Screen / Reddit gameplay**, or **100% Omni full-video AI slop**. Allowed v1 styles: `style-documentary-collage`, `style-kinetic-typography`, `style-whiteboard-blueprint`, `style-data-rankings`, `style-animated-maps`, `style-3d-explainer`, and `style-ai-studio-cgi` (hybrid short Omni hooks only, max 1–2 clips of 3–6s).
- **Cadence & Hook:** Hook within `0.0s–1.5s`, visual beat every `1.5s–2.6s`, narrative turn around `10s–13s`, max `1–6` hero words per frame inside the central `70%` safe zone.
- **Honest AI Disclosure:** Preserve SynthID/C2PA metadata on generated media and include platform AI disclosure checklist in `metadata.json`. Avoid YMYL impersonation personas (medical, legal, financial, political advice).

## 2. Linux CPU Toolchain & Commercial License Guardrails
- **Composition Engine:** Use **HyperFrames** (`HYPERFRAMES_NO_TELEMETRY=1 ORT_DISABLE_TELEMETRY=1`, `--no-low-memory-mode`, local vendored JS/fonts) + **FFmpeg** (`-pix_fmt yuv420p`, `-g 1` for source clips, `faststart`). Never use `Remotion`, `MoviePy`, or `Blender EEVEE` on CPU-only Linux VMs.
- **Forbidden Non-Commercial / Broken Tools:**
  - NEVER use `edge-tts` (no commercial license, broken auth). Use `gemini-3.8-flash-tts` (`v1beta`).
  - NEVER use `rembg` with `bria-rmbg` (`CC BY-NC 4.0`, OOM risk). Use `-m isnet-general-use` or `-m u2net_human_seg` sequentially with `CPUExecutionProvider`.
  - NEVER use `BBC Sound Effects` (non-commercial RemArc license) or `Pixabay Music` (Content ID risk). Use `scripts/synth_foley.py`, `lyria-4`/`lyria-3-clip-preview`, or verified CC0/royalty-free audio.
- **Asset Licensing:** Every external asset must be logged in `rights_manifest.json` with verified public-domain (`publicdomain`/`cc0`) or permissive license (`cc-by` with attribution). Reject unlabeled `archive.org` items and Library of Congress `"no known restrictions"` items without explicit PD verification.
- **FFmpeg Safety:** Always invoke FFmpeg through `scripts/ffmpeg_safe.py` (drains stderr + enforces timeout). Never apply `loudnorm` to SFX shorter than `3s`; always finish master audio mix at `48000 Hz`, `-14 LUFS`, `-1 dBTP`.

## 3. Gemini API Guardrails (`google-genai >= 3.8.0`)
- **API Version Routing:** Use `api_version="v1beta"` for `gemini-nano-banana-3` (`background="transparent"`, `mime_type="image/png"`, `image_config.task`), `gemini-3.8-flash-tts`, `gemini-transcribe-1`, `lyria-4`, `lyria-3-clip-preview`, and `gemini-decision-2`.
- **Key Hygiene:** Never print, log, or commit `GEMINI_API_KEY` or `GOOGLE_API_KEY`. Load keys from environment or `~/.config/viral-shorts-studio/.env`.
- **Mandatory Parameter Rules:**
  - Video analysis (`< 5 min`): use static FPS sampling (`2 fps` body / `4 fps` hook `0–5s`); avoid unstable `agentic` video processing.
  - `gemini-3.8-flash-tts`: serialize requests (`concurrency=1`), 1 contiguous call per script when possible, then align word timestamps with `gemini-transcribe-1` (slicing `word_info` offsets as **UTF-8 bytes**).
  - `gemini-nano-banana-3`: omit `max_output_tokens`, never pass `thinking_level="low"`, set HTTP timeout `>= 300_000 ms`. Prefer `background="transparent"` RGBA PNG over `rembg` for synthetic assets.
  - `gemini-omni-1.2-flash`: use natural-language asset binding (no `<FIRST_FRAME>` tags), cap clips to `3s–6s` inside `style-ai-studio-cgi` unless user explicitly overrides budget.
- **Pre-Spend Pause & Ledger:** Always estimate and log API costs in `cost_ledger.json`. Pause for user confirmation before spending more than `USD 1.00` on a single video.

## 4. Mandatory QA Gates (0–3)
Never ship a video without passing:
- **Gate 0 (Beat Sheet):** `scripts/validate_beatsheet.py` (duration target, hook timing, anti-slop style check, budget cap).
- **Gate 1 (Assets & Cutouts):** `tactile_studio.py gate1-sheet` checkerboard inspection (zero halos, zero opaque boxes, valid `rights_manifest.json`).
- **Gate 2 (Pre-Render Composition):** `hyperframes lint` (0 errors) + multi-frame snapshot grid inspected via `scripts/qa_decision.py` (`gemini-decision-2`) or `video-qa-reviewer`.
- **Gate 3 (Final Master MP4):** `scripts/audit_motion.py` (FPS, LUFS/TP, dead-air, 4-frame seam strips, anti-slideshow 2D FFT) + `video-qa-reviewer` cold visual audit.
