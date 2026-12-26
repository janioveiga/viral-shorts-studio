---
name: style-ai-studio-cgi
description: Visual style v1 #7. Hybrid dark-studio CGI visual metaphors pairing Nano Banana 3 hero renders with max 1-2 short Gemini Omni 1.2 Flash image-to-video clips (3s-6s) assembled with HyperFrames captions and Foley (inspired by @igao.ia).
---

# Style 7 — AI Studio CGI Metaphor (`Nano Banana 3 + Short Omni`)

*Inspired by dark-studio tech/product CGI metaphors (`@igao.ia`), engineered to stay affordable and platform-safe.*

## Hybrid Cost-Safe Recipe (Never 100% Omni)
- **Hero Stills (`60–75%` of runtime):** Generate dark-studio product/metaphor scenes with **`gemini-nano-banana-3`** (`2K`, `9:16`, dark reflective tabletop, rim lighting in cyan `#38BDF8` / warm amber `#F59E0B` / teal `#14B8A6`) plus transparent foreground props (`background="transparent"`) animated via 2.5D parallax and physical entrances in HyperFrames.
- **Hero Motion Cuts (`25–40%` of runtime, STRICT CAP):** Use **`gemini-omni-1.2-flash`** (`720p` or `1080p`, `9:16`, `--first-frame` or `--first-frame` + `--last-frame` natural-language binding) for **at most 1–2 hero transformation shots of `3s–6s` each** (e.g., speaker opening to reveal a glowing brain, liquid metal morphing into a chip). Always transcode Omni output with `ensure_all_intra` (`-g 1`) before dropping into HyperFrames.
- **Mandatory Disclosure:** Always mark `ai_disclosure.contains_synthetic_media = true` (YouTube altered content, TikTok AIGC, Instagram `AI info`). Never strip C2PA/SynthID.
- **Budget Cap:** Default soft cap for this style is **`USD 1.50/video`** (~`USD 0.90–1.30` for 40s with 1–2 short Omni clips vs. `USD 3.90–4.70+` for full Omni). Pause for user approval before calling Omni.
- **SFX:** `bass_drop`, `riser`, `neon_hum`, `whoosh`, `ui_click` (strip Omni audio if mixing custom narration + Foley).
- **Finishing Grade:** `scripts/style_grade.py --look C`.
