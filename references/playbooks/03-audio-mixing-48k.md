# Playbook 03 — Broadcast 48 kHz Audio Mixing (`-14 LUFS`, `-1 dBTP`)

1. **Standardize every stem to `48000 Hz`:**
   - Voiceover (`voiceover.wav`): mono 48 kHz, high-pass at `75 Hz` to remove sub rumble.
   - Foley (`foley.wav`): synthesized natively at `48000 Hz` via `scripts/synth_foley.py`, capped at `-3 dBTP`. **Never run `loudnorm` on SFX shorter than 3 seconds** (causes distortion/gain pumping).
   - Music (`music.wav`): `lyria-4` (48 kHz stereo) or CC0 track, ducked under voiceover via `sidechaincompress=threshold=0.025:ratio=6:attack=15:release=220`.
2. **Two-pass master `loudnorm`:**
   - `scripts/audio_mix.py` measures pass 1 (`input_i`, `input_tp`, `input_lra`, `input_thresh`, `target_offset`) and applies linear pass 2 targeting `-14 LUFS` / `-1.0 dBTP`.
   - Always append `,aresample=48000` and `-ar 48000` after `loudnorm` (FFmpeg's `loudnorm` internally upsamples to 192 kHz).
3. **Final mux:** Encode AAC stereo `192k` at `48000 Hz` with `-movflags +faststart`.
