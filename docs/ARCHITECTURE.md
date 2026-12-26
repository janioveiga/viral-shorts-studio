# Architecture & Engineering Decisions — `viral-shorts-studio`

## 1. Core Philosophy
1. **Zero LLM Math:** All FFmpeg pipelines, audio loudness passes, timestamp byte-slicing, cost accounting, and contact-sheet tiling live in deterministic Python scripts (`scripts/`). The agent focuses on creative direction, beat sheets, HTML/JS composition, and QA decisions.
2. **Progressive Token Budget:** One compact permanent rule file (`rules/AGENTS.md`, ~4 KB) plus lean `SKILL.md` files loaded only when needed keeps resident context under ~10% of Antigravity's customization budget, with zero MCP server overhead.
3. **Cold-Context QA:** Three dedicated subagents (`viral-deconstructor`, `rights-and-slop-auditor`, `video-qa-reviewer`) isolate raw frames and judge quality without confirmation bias from the authoring turn.

## 2. Why HyperFrames + FFmpeg (Not Remotion / MoviePy / Blender)
- **HyperFrames (Apache-2.0):** Native `lint`, `snapshot`, and `render` over plain HTML/CSS/GSAP/Three.js/D3/Rough.js without React bundling overhead or commercial team licensing restrictions. Runs reliably on Linux CPU VMs with `--no-low-memory-mode` and vendored offline JS.
- **FFmpeg:** Handles all-intra `-g 1` clip transcoding, scene-cut detection (`scdet`), 48 kHz sidechain ducking + two-pass `loudnorm` (`-14 LUFS`, `-1 dBTP`), and final `yuv420p` `+faststart` muxing. Every call runs through `scripts/ffmpeg_safe.py` to drain `stderr` and enforce timeouts.
- **Three.js over Blender on CPU VMs:** Blender EEVEE requires GPU acceleration; Three.js running deterministically under GSAP (`window.__timelines`) renders stylized 3D geometric explainers and CC0 `.glb` object HUDs in seconds on CPU.

## 3. Gemini API Integration Map (`google-genai >= 3.8.0`)

| Stage | Model | API Surface | Purpose |
| :--- | :--- | :--- | :--- |
| Reverse-engineering | `gemini-helium` | `v1` Interactions | Static FPS video understanding → `deconstruction.json` |
| Scripting & beat sheets | `gemini-helium` / `gemini-4-neon` | `v1` Interactions | Structured JSON beat sheets & metadata |
| Synthetic visual assets | `gemini-nano-banana-3` | `v1beta` Interactions | 2K PNG with native `background="transparent"` alpha |
| Short CGI hero motion | `gemini-omni-1.2-flash` | `v1` Interactions | Max 1–2 clips (`3s–6s`) in `style-ai-studio-cgi` |
| Voiceover (PT-BR / EN) | `gemini-3.8-flash-tts` | `v1beta` Interactions | Serial (`concurrency=1`) 48 kHz narration via `speech_config` |
| Word-level alignment | `gemini-transcribe-1` | `v1beta` Interactions | Verbatim + `word` timestamps (UTF-8 byte offsets) |
| Music beds | `lyria-4` / `lyria-3-clip-preview` | `v1beta` Interactions | 48 kHz stereo instrumental underscores |
| Visual QA Stage 1 | `gemini-decision-2` | `v1beta` Decisions | Ultra-low-cost calibrated yes/no on contact sheets |

## 4. Safety & Commercial Compliance
- **`hooks.json` (`PreToolUse`):** Automatically blocks `edge-tts`, `bria-rmbg` (`CC BY-NC 4.0`), `BBC Sound Effects` (`RemArc`), and shell commands that echo `GEMINI_API_KEY`.
- **License-strict `archive_fetcher.py`:** Only fetches `archive.org` and Wikimedia Commons items with explicit `publicdomain`, `cc0`, or `cc-by` license metadata.
- **Cost Ledger (`cost_ledger.json`):** Logs every API call and enforces a soft cap (`USD 1.00/video` default, `USD 1.50` for `style-ai-studio-cgi`).
