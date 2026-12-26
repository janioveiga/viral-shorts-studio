# Getting Started & Operator Guide

## 1. Quick Setup (Linux / Ubuntu 24.04)
```bash
git clone https://github.com/janioveiga/viral-shorts-studio.git \
  ~/.gemini/config/plugins/viral-shorts-studio

bash ~/.gemini/config/plugins/viral-shorts-studio/scripts/setup_env.sh
```

## 2. Configure Gemini API Key
Never place API keys inside any git repository. Store your key with restricted permissions:
```bash
mkdir -p ~/.config/viral-shorts-studio && chmod 700 ~/.config/viral-shorts-studio
umask 077 && printf 'GEMINI_API_KEY=YOUR_KEY_HERE\n' > ~/.config/viral-shorts-studio/.env
```

## 3. Run Unit Tests & Phase 0 Smoke Test
```bash
VENV="$HOME/.local/share/viral-shorts-studio/venv/bin/python"
PLUGIN="$HOME/.gemini/config/plugins/viral-shorts-studio"

# Offline unit tests (0 API cost)
$VENV -m unittest discover -s "$PLUGIN/tests" -v

# Live smoke test (~USD 0.05–0.10: Gemini API + HyperFrames Three.js CPU render)
$VENV "$PLUGIN/scripts/smoke_test.py" -o /tmp/vss_smoke_test
```

## 4. Producing Your First Video Step-by-Step

1. **Reverse-engineer a reference (optional):**
   ```bash
   $VENV "$PLUGIN/scripts/deconstruct_video.py" <youtube_url_or_mp4> -o work/demo/deconstruction.json
   ```
2. **Validate Gate 0 beat sheet:**
   ```bash
   $VENV "$PLUGIN/scripts/validate_beatsheet.py" work/demo/beatsheet.json
   ```
3. **Generate TTS + word timestamps + Foley + broadcast mix:**
   ```bash
   $VENV "$PLUGIN/scripts/tts_and_align.py" work/demo/beatsheet.json -o work/demo/audio --voice Kore --language pt-BR
   $VENV "$PLUGIN/scripts/synth_foley.py" work/demo/audio/foley_cues.json work/demo/audio/foley.wav
   $VENV "$PLUGIN/scripts/audio_mix.py" work/demo/audio/master_mix.wav --vo work/demo/audio/voiceover.wav --foley work/demo/audio/foley.wav
   $VENV "$PLUGIN/scripts/captions_builder.py" work/demo/audio/words.json -o work/demo/captions
   ```
4. **Lint, snapshot (Gate 2), render & grade:**
   ```bash
   $VENV "$PLUGIN/scripts/compose_hyperframes.py" lint work/demo/composition
   $VENV "$PLUGIN/scripts/compose_hyperframes.py" snapshot work/demo/composition --at 0.5,2.0,4.0,6.0 -o work/demo/audit
   $VENV "$PLUGIN/scripts/compose_hyperframes.py" render work/demo/composition -o work/demo/out_smooth30.mp4 --audio work/demo/audio/master_mix.wav
   $VENV "$PLUGIN/scripts/style_grade.py" work/demo/out_smooth30.mp4 work/demo/out_master.mp4 --look C
   ```
5. **Run Gate 3 forensic audit + package delivery:**
   ```bash
   $VENV "$PLUGIN/scripts/audit_motion.py" work/demo/out_master.mp4 -o work/demo/audit
   $VENV "$PLUGIN/scripts/qa_decision.py" work/demo/audit/gate3_sheet.png --gate gate3
   $VENV "$PLUGIN/scripts/package_delivery.py" demo work/demo/out_master.mp4 -o dist --srt work/demo/audio/captions.srt
   ```

## 5. Troubleshooting
- **HyperFrames lint error `missing_timeline_registry`:** Make sure your HTML script loads `./vendor/gsap.min.js` and assigns `window.__timelines["<composition-id>"] = tl;`.
- **TTS 400 error on `speech_config`:** Ensure `google-genai >= 3.8.0` and `api_version="v1beta"`, passing `speech_config` as a list `[{"voice": "Kore"}]` and `response_format={"type": "audio"}`.
- **Blank Three.js frames in render:** Pass `preserveDrawingBuffer: true` to `THREE.WebGLRenderer` and drive `drawAt(t)` from the GSAP timeline `onUpdate` hook instead of `requestAnimationFrame`.
- **Slow renders on low-RAM VMs:** Pass `--workers 1` (4 GB RAM) or `--workers 2` (8 GB RAM) to `compose_hyperframes.py render`.
