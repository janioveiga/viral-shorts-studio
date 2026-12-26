# Playbook 04 — Anti-Slop, Licensing & Platform Survival Rules

## 1. Platform Monetization & Labeling Reality
- **YouTube Shorts (YPP):** Inauthentic/template/mass-produced content is demonetized. Shorts ad RPM is low (`USD 0.02–0.15/1k`); treat Shorts as audience/funnel acquisition plus YPP bonus, not pure AdSense. Set `containsSyntheticMedia = true` when using synthetic visuals/voice.
- **TikTok Creator Rewards Program (CRP):** Requires **videos > 60 seconds** (`62–70s` recommended), original narrative value, and AIGC disclosure. Purely AI-generated clips and split-screen reposts are rejected.
- **Instagram Reels:** No open per-view ad share; unlabeled realistic AI content loses recommendation eligibility. Always label synthetic CGI content (`AI info`).

## 2. Commercial License Allowlist
| Source / Tool | Status | Rule |
| :--- | :--- | :--- |
| Gemini API outputs (`NB3`, `TTS`, `Lyria`, `Omni`) | Allowed | Preserve SynthID/C2PA; log in `rights_manifest.json` |
| `scripts/synth_foley.py` (procedural) | Allowed | 100% original 48 kHz WAV |
| `archive.org` / Wikimedia Commons | Allowed w/ filter | Require explicit `publicdomain`, `cc0`, or `cc-by` (+ attribution) |
| `rembg` (`isnet-general-use`, `u2net_human_seg`) | Allowed | Apache-2.0 / MIT |
| `bria-rmbg` (`rembg` default) | **BLOCKED** | CC BY-NC 4.0 (non-commercial) |
| `edge-tts` | **BLOCKED** | Non-commercial & broken auth |
| `BBC Sound Effects` / `Pixabay Music` | **BLOCKED** | RemArc non-commercial / YouTube Content ID risk |
| LoC `"no known restrictions"` | **BLOCKED** | Not a clean PD guarantee without item-level verification |
