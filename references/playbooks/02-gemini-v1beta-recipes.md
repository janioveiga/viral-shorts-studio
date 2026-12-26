# Playbook 02 — Gemini API (`google-genai >= 3.8.0`) Recipes

## 1. `v1` vs `v1beta` Routing
- **`v1` (default):** `gemini-helium`, `gemini-4-neon`, `gemini-3.5-flash-lite` text/JSON, static video understanding, `gemini-omni-1.2-flash`.
- **`v1beta` (`api_version="v1beta"`):**
  - `gemini-nano-banana-3` with `background="transparent"`, `mime_type="image/png"`, `image_size="8K"`, `image_config.task`.
  - `gemini-3.8-flash-tts` / `gemini-3.8-flash-lite-tts` (`speech_config`).
  - `gemini-transcribe-1` (`transcription_config`, `word` timestamps).
  - `lyria-4` / `lyria-3.5` / `lyria-3-clip-preview`.
  - `gemini-decision-2` (`client.decisions.create`).

## 2. Hard Rules & Gotchas
- **API key precedence:** Store key in `~/.config/viral-shorts-studio/.env` (`chmod 600`) or `GEMINI_API_KEY`. Never commit `.env` or echo keys.
- **Nano Banana 3:** Omit `max_output_tokens`, never pass `thinking_level="low"` (use `"minimal"`, `"medium"`, or `"high"`), set timeout `>= 300_000 ms`.
- **TTS 3.8:** Run serially (`concurrency=1`), 1 contiguous script call per short, then align words via `gemini-transcribe-1`. Slice `word_info.start_index` / `end_index` as **UTF-8 bytes**, never Python character indices!
- **Lyria 4:** Instrumental-only references (vocals fail `PROHIBITED_CONTENT`), timeout `>= 300_000 ms`, ~45s–5 min WAV/MP3. Use `lyria-3-clip-preview` for 30s clips.
- **Omni 1.2 Flash:** Natural-language asset binding (no `<FIRST_FRAME>` tags). Capped at 1–2 clips of `3s–6s` inside `style-ai-studio-cgi`.
- **Decision 2:** Evaluates contact sheets at `resolution="ultra_high"` for `0` output tokens (~`USD 0.00025`/sheet). `noul` spans `[0, 1]`.
