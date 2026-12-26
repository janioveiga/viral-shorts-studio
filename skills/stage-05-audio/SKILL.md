---
name: stage-05-audio
description: Stage 5 of Viral Shorts Studio. Generates PT-BR/EN narration with Gemini 3.8 TTS (serialized), aligns word timestamps with Gemini Transcribe 1 (UTF-8 bytes), synthesizes 48 kHz procedural Foley and Lyria music, and mixes to -14 LUFS.
---

# Stage 05 — Voiceover, Word Alignment, Foley & Broadcast Mix

1. **Synthesize narration + word timestamps (`concurrency=1`):**
   ```bash
   python scripts/tts_and_align.py work/<slug>/beatsheet.json \
     -o work/<slug>/audio --voice Kore --language pt-BR \
     --ledger work/<slug>/cost_ledger.json
   ```
   Produces `voiceover.wav` (48 kHz mono), `words.json`, and `captions.srt`.
2. **Generate music bed (optional):**
   - For videos `> 30s`: use `lyria-4` (`v1beta`, WAV 48 kHz, instrumental only) via `scripts/gemini_client.py`.
   - For clips `<= 30s` or zero-cost code runs: use `lyria-3-clip-preview` or `synth_foley.py` with `"underscore": true`.
3. **Synthesize synchronized Foley SFX (`48 kHz`):**
   Write `work/<slug>/audio/foley_cues.json` hitting every physical entrance and cut (`whoosh`, `paper_rip`, `stamp_slam`, `brass_clank`, `tick`, `riser`, `pin`, `ui_click`, `chalk`, `bass_drop`) and run:
   ```bash
   python scripts/synth_foley.py work/<slug>/audio/foley_cues.json work/<slug>/audio/foley.wav
   ```
4. **Master broadcast mix (`-14 LUFS`, `-1 dBTP`, `48000 Hz`):**
   Never run `loudnorm` on raw SFX `< 3s`. Mix everything cleanly with sidechain ducking:
   ```bash
   python scripts/audio_mix.py work/<slug>/audio/master_mix.wav \
     --vo work/<slug>/audio/voiceover.wav \
     --music work/<slug>/audio/music.wav \
     --foley work/<slug>/audio/foley.wav
   ```
