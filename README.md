<p align="center">
  <img src="./assets/logo.svg" alt="Viral Shorts Studio Logo" width="112" />
</p>

<h1 align="center">Viral Shorts Studio</h1>

<p align="center">
  <strong>Multi-Style Antigravity Plugin for Viral 9:16 Vertical Shorts</strong><br/>
  Reverse-Engineering · Gemini API (`v1beta`) · HyperFrames + Three.js + D3 + Rough.js + FFmpeg · 3-Gate Visual QA
</p>

---

## Why This Exists

Most AI short-video tools lock you into SaaS subscriptions or output generic PowerPoint slideshows ("AI slop") that get demonetized on YouTube Shorts, TikTok, and Instagram Reels.

**Viral Shorts Studio (`viral-shorts-studio`)** is an open-source, Linux-native **Antigravity plugin** built around tools the coding agent executes directly from the terminal — paired with the **Gemini API** as the unified AI engine (video reverse-engineering, scripting, `Nano Banana 3` RGBA images, `Gemini 3.8 TTS` PT-BR narration, `Gemini Transcribe 1` word timestamps, `Lyria 4` music, short `Omni 1.2 Flash` CGI hooks, and `Gemini Decision 2` visual QA).

- **US\$ 0/month in third-party SaaS tools** (only pay-per-use Gemini API — typically **US\$ 0.10–0.70 per 40s video**).
- **7 Production Styles in v1** (selected automatically from viral reverse-engineering or chosen by prompt).
- **Built-in Anti-Slop, Commercial License & Budget Guardrails** (`rules/AGENTS.md` + `hooks.json` + Gate 0–3 QA).
- **Adapted for Linux CPU VMs** (zero GPU required, offline vendored JS + OFL fonts, no macOS dependencies, no non-commercial models).

---

## The 7 v1 Visual Styles

| # | Style Skill | Visual Aesthetic | Local Engine | Est. Gemini Cost (40s) |
| :-: | :--- | :--- | :--- | :---: |
| 1 | `style-documentary-collage` | Editorial mixed-media paper, Polaroids, 10fps CRT / 12fps Parchment (*Vox / EarnEdits*, adapted from `99phx/documentary-collage-motion` MIT) | HyperFrames + `tactile_studio` + `roto_studio` + `style_grade` | US\$ 0.43–0.70 *(~0.14–0.24 w/ PD archive)* |
| 2 | `style-kinetic-typography` | High-contrast kinetic typography + active-word spring captions (*Hormozi / Tech Explainer*) | HyperFrames + `captions_builder` | US\$ 0.10–0.18 |
| 3 | `style-whiteboard-blueprint` | Progressive hand-drawn SVG/blueprint diagrams (*MinutePhysics*) | HyperFrames + `rough.js` | US\$ 0.11–0.19 |
| 4 | `style-data-rankings` | Authoritative animated bar races, scale comparisons & cited rankings (*Dark Explain*) | HyperFrames + `d3.min.js` | US\$ 0.10–0.31 |
| 5 | `style-animated-maps` | Deterministic geographic storytelling with exact borders & geodesic arcs (*Vox Atlas*) | HyperFrames + `d3-geo` + `topojson-client` | US\$ 0.11–0.19 |
| 6 | `style-3d-explainer` | Dark-mode neon 3D geometric metaphors or CC0 `.glb` object + synchronized HTML HUD (*@mestre.labs / @notedropguitar*) | HyperFrames + `three.min.js` (WebGL) | US\$ 0.10–0.20 |
| 7 | `style-ai-studio-cgi` | Dark-studio CGI visual metaphors using `Nano Banana 3` + max 1–2 short `Omni 1.2 Flash` clips (`3s–6s`, *@igao.ia*) | Nano Banana 3 + short Omni + HyperFrames | US\$ 0.90–1.30 |

> **Blocked by default:** Ken Burns / static slideshows, Split-Screen / Reddit gameplay, and 100% Omni full-video AI slop (demonetization risk + high cost).

### Gemini API Tier Support (Live-Verified)

| Capability | Model | Free Tier | Paid Tier |
| :--- | :--- | :---: | :---: |
| Scripting, JSON beat sheets & viral video reverse-engineering | `gemini-helium` | ✅ Works | ✅ Works |
| Expressive PT-BR / EN voiceover | `gemini-3.8-flash-tts` (`v1beta`) | ✅ Works | ✅ Works |
| Word-level timestamp alignment | `gemini-transcribe-1` (`v1beta`) | ✅ Works | ✅ Works |
| Automated contact-sheet visual QA | `gemini-decision-2` (`v1beta`) | ✅ Works | ✅ Works |
| Transparent RGBA 2K images (`Nano Banana 3`) | `gemini-nano-banana-3` (`v1beta`) | ❌ Paid only (`429`) | ✅ Works |
| Full instrumental music beds (`Lyria 4`) | `lyria-4` / `lyria-3-clip-preview` | ❌ Paid only (`429`) | ✅ Works |
| Hybrid short CGI video motion (`style-ai-studio-cgi`) | `gemini-omni-1.2-flash` | ❌ Paid only (`429`) | ✅ Works |

> **Zero-cost start:** Styles #1 through #6 run end-to-end on the **Gemini Free Tier** using HyperFrames + Three.js + D3 + Rough.js + PD archival assets + 48 kHz procedural Foley/underscore (`USD 0.00/video`). Upgrading to Paid Tier unlocks `Nano Banana 3`, `Lyria 4`, and `style-ai-studio-cgi` automatically with zero code changes.

---

## Installation

### Option 1 — Global Antigravity Plugin (Recommended)
```bash
git clone https://github.com/janioveiga/viral-shorts-studio.git \
  ~/.gemini/config/plugins/viral-shorts-studio
```

### Option 2 — Per-Workspace Plugin
```bash
git clone https://github.com/janioveiga/viral-shorts-studio.git \
  .agents/plugins/viral-shorts-studio
```

### Install Linux Dependencies & Offline Libraries
```bash
bash ~/.gemini/config/plugins/viral-shorts-studio/scripts/setup_env.sh
```

### Configure Your Gemini API Key (Never Commit to Git!)
Save your key in `~/.config/viral-shorts-studio/.env` (chmod `600`) or export `GEMINI_API_KEY`:
```bash
mkdir -p ~/.config/viral-shorts-studio && chmod 700 ~/.config/viral-shorts-studio
umask 077 && printf 'GEMINI_API_KEY=your_key_here\n' > ~/.config/viral-shorts-studio/.env
```

### Verify Your Environment (Phase 0 Smoke Test)
```bash
~/.local/share/viral-shorts-studio/venv/bin/python \
  ~/.gemini/config/plugins/viral-shorts-studio/scripts/smoke_test.py -o /tmp/vss_smoke_test
```

---

## End-to-End 9-Stage Pipeline

```text
01 Viral Research  ──▶  02 Reverse-Engineer  ──▶  03 Script & Beat Sheet (Gate 0 + Budget Pause)
                                                               │
06 Compose (HyperFrames) ◀── 05 Audio (TTS + Transcribe + Foley + -14 LUFS) ◀── 04 Assets (Gate 1)
         │
07 Captions (Single-Pass HTML / ASS) ──▶ 08 Forensic QA (Gate 2 & Gate 3 + Cold Reviewer) ──▶ 09 Delivery (`dist/<slug>/`)
```

---

## Bundle Structure

```text
viral-shorts-studio/
├── plugin.json                        # Antigravity plugin manifest
├── hooks.json                         # PreToolUse safety guard (blocks edge-tts, bria-rmbg, BBC, key leaks)
├── LICENSE                            # MIT License
├── THIRD_PARTY_NOTICES.md             # Attribution to 99phx/documentary-collage-motion (MIT) & deps
├── assets/logo.svg
├── rules/AGENTS.md                    # Permanent Anti-Slop, Linux CPU, Gemini API & QA guardrails
├── agents/
│   ├── video-qa-reviewer.md           # Cold-context Gate 1–3 visual QA director
│   ├── rights-and-slop-auditor.md     # Pre-spend & pre-delivery policy/license auditor
│   └── viral-deconstructor.md         # Reverse-engineering subagent
├── skills/
│   ├── viral-video-studio/            # Master orchestrator
│   ├── stage-01-viral-research/ .. stage-09-delivery/
│   └── style-documentary-collage/ .. style-ai-studio-cgi/   # 7 v1 styles
├── references/
│   ├── schemas/                       # beatsheet, rights_manifest, cost_ledger JSON schemas
│   ├── styles/                        # Catalog matrix & style guidelines
│   ├── playbooks/                     # Linux CPU, Gemini v1beta, 48kHz audio, platform rules
│   └── templates/hyperframes-9x16/    # Starter 9:16 HTML + offline vendored GSAP/Three/D3/TopoJSON/Rough
├── scripts/                           # Deterministic Python/Bash studio toolchain
├── tests/test_studio.py               # Automated unit & integration tests
└── docs/                              # Architecture & getting started guides
```

---

## Starter Prompts

- *"Use `viral-video-studio` to reverse-engineer `<link>` and produce a 35s 9:16 Portuguese short in `style-3d-explainer` explaining how SISU weighted averages work, passing Gates 0–3."*
- *"Use `viral-video-studio` to create a 30s `style-documentary-collage` short about the invention of credit cards in Look A 10fps CRT with Gemini TTS PT-BR, synchronized Foley, and 3-Gate QA."*
- *"Use `viral-video-studio` to build a 35s `style-data-rankings` short comparing the 5 largest dams on Earth with D3.js animations and cited sources."*

---

## Documentation & Attribution

- [Architecture & Design Decisions](./docs/ARCHITECTURE.md)
- [Getting Started & Troubleshooting](./docs/GETTING_STARTED.md)
- [Third-Party Notices & MIT Attribution](./THIRD_PARTY_NOTICES.md) — includes full attribution to [`99phx/documentary-collage-motion`](https://github.com/99phx/documentary-collage-motion) (Copyright (c) 2026 Paul Dantas, MIT License).
