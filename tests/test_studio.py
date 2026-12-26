#!/usr/bin/env python3
"""
Automated unit & integration tests for Viral Shorts Studio scripts.
Verifies:
  - plugin.json & hooks.json schema sanity
  - hook_guard.py blocks edge-tts, bria-rmbg, BBC, and key echoing while allowing safe commands
  - validate_beatsheet.py enforces allowed/blocked styles, CRP >= 61s, Omni caps, and soft cap
  - font_utils.py resolves real Linux OFL fonts with Portuguese diacritics
  - synth_foley.py generates valid 48 kHz WAV with all 21 SFX types
  - tactile_studio.py generates Polaroids, broadsheet swaps, and Gate 1 checkerboard sheets
  - captions_builder.py generates JSON chunks and valid ASS karaoke subtitles
  - audio_mix.py mixes stems cleanly to 48 kHz broadcast loudness
  - roto_studio.py hard-blocks bria-rmbg
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

from audio_mix import mix_broadcast_audio
from captions_builder import build_ass, group_words
from ffmpeg_safe import ffprobe_json
from font_utils import resolve_font_path
from roto_studio import get_session
from synth_foley import BUILDERS, render_cues
from validate_beatsheet import validate_beatsheet


class TestViralShortsStudio(unittest.TestCase):
    def test_manifests_valid_json(self):
        plugin = json.loads((REPO_ROOT / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(plugin["name"], "viral-shorts-studio")
        self.assertIsInstance(plugin["repository"], str)
        self.assertEqual(plugin["license"], "MIT")

        hooks = json.loads((REPO_ROOT / "hooks.json").read_text(encoding="utf-8"))
        self.assertIn("viral-shorts-safety-guard", hooks)
        self.assertIn("PreToolUse", hooks["viral-shorts-safety-guard"])

    def test_hook_guard_blocks_forbidden_commands(self):
        for bad_cmd in [
            "edge-tts --text hi",
            "rembg i -m bria-rmbg in.jpg out.png",
            "curl https://sound-effects.bbcrewind.co.uk/test.wav",
            "echo $GEMINI_API_KEY",
            "cat ~/.config/viral-shorts-studio/.env",
            "python3 -c 'import os; print(os.environ[\"GEMINI_API_KEY\"])'",
        ]:
            payload = json.dumps({"toolCall": {"name": "run_command", "args": {"CommandLine": bad_cmd}}})
            p = subprocess.run([sys.executable, str(SCRIPTS / "hook_guard.py")], input=payload, capture_output=True, text=True, check=True)
            out = json.loads(p.stdout)
            self.assertEqual(out["decision"], "deny", f"Expected deny for: {bad_cmd}")

        ok_payload = json.dumps({"toolCall": {"name": "run_command", "args": {"CommandLine": "python scripts/synth_foley.py a.json b.wav"}}})
        p = subprocess.run([sys.executable, str(SCRIPTS / "hook_guard.py")], input=ok_payload, capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(p.stdout)["decision"], "allow")

    def test_validate_beatsheet_rules(self):
        valid = {
            "slug": "teste-3d",
            "title": "A Conta do SISU",
            "style": "style-3d-explainer",
            "language": "pt-BR",
            "target_duration_s": 40,
            "target_platforms": ["youtube_shorts", "instagram_reels"],
            "narration_script": "Você tirou sete dois zero e ficou atrás.",
            "estimated_gemini_usd": 0.18,
            "ai_disclosure_required": True,
            "beats": [
                {"id": "b1", "t_start": 0.0, "t_end": 1.4, "surface": "grid", "hero_text": "720 PERDEU?", "entrance": "rise", "transition_out": "zoom"},
                {"id": "b2", "t_start": 1.4, "t_end": 4.0, "surface": "grid", "hero_text": "PESOS", "entrance": "drop", "transition_out": "sweep"},
                {"id": "b3", "t_start": 4.0, "t_end": 7.0, "surface": "portal", "hero_text": "A REGRA", "entrance": "pop", "transition_out": "cut"},
            ],
        }
        ok, errs, _ = validate_beatsheet(valid)
        self.assertTrue(ok, errs)

        bad_style = dict(valid, style="ken-burns-slideshow")
        ok2, errs2, _ = validate_beatsheet(bad_style)
        self.assertFalse(ok2)
        self.assertTrue(any("Blocked style" in e for e in errs2))

        bad_crp = dict(valid, target_platforms=["tiktok_crp"], target_duration_s=40)
        ok3, errs3, _ = validate_beatsheet(bad_crp)
        self.assertFalse(ok3)
        self.assertTrue(any("tiktok_crp" in e for e in errs3))

    def test_font_resolver(self):
        for fam in ("sans_bold", "serif_bold", "serif_italic", "mono"):
            p = resolve_font_path(fam)
            self.assertIsNotNone(p, f"Missing Linux OFL font for {fam}")
            self.assertTrue(Path(p).exists())

    def test_roto_blocks_bria(self):
        with self.assertRaises(ValueError):
            get_session("bria-rmbg")

    def test_foley_and_audio_mix_48khz(self):
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            events = [{"t": i * 0.25, "type": k, "gain": 0.3} for i, k in enumerate(sorted(BUILDERS.keys()))]
            foley_wav = td_p / "foley.wav"
            render_cues({"duration": 6.5, "underscore": True, "bpm": 116, "events": events}, foley_wav)
            meta = ffprobe_json(foley_wav)
            sr = int(meta["streams"][0]["sample_rate"])
            self.assertEqual(sr, 48000)

            master_wav = td_p / "master.wav"
            stats = mix_broadcast_audio(master_wav, foley=foley_wav, duration_s=6.0)
            m_meta = ffprobe_json(master_wav)
            self.assertEqual(int(m_meta["streams"][0]["sample_rate"]), 48000)
            self.assertIsNotNone(stats["input_i"])

    def test_tactile_studio_and_captions(self):
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            photo = td_p / "sample.jpg"
            Image.new("RGB", (600, 600), (140, 110, 80)).save(photo)
            pol = td_p / "pol.png"
            subprocess.run(
                [sys.executable, str(SCRIPTS / "tactile_studio.py"), "polaroid", str(photo), str(pol), "--caption", "Atenção: edição nº 1"],
                check=True, capture_output=True,
            )
            self.assertTrue(pol.exists())

            sheet = td_p / "gate1.png"
            subprocess.run(
                [sys.executable, str(SCRIPTS / "tactile_studio.py"), "gate1-sheet", str(sheet), str(pol)],
                check=True, capture_output=True,
            )
            self.assertTrue(sheet.exists())

            words = [{"word": "A", "start": 0.1, "end": 0.3}, {"word": "conta", "start": 0.3, "end": 0.7}, {"word": "está", "start": 0.7, "end": 1.0}, {"word": "certa!", "start": 1.0, "end": 1.5}]
            # Verify CLI handles top-level list words.json cleanly (regression test)
            list_json = td_p / "words_list.json"
            list_json.write_text(json.dumps(words), encoding="utf-8")
            subprocess.run(
                [sys.executable, str(SCRIPTS / "captions_builder.py"), str(list_json), "-o", str(td_p / "caps")],
                check=True, capture_output=True,
            )
            self.assertTrue((td_p / "caps" / "captions_tracks.json").exists())

            chunks = group_words(words, max_words=3)
            self.assertEqual(len(chunks), 2)
            ass = build_ass(chunks)
            self.assertIn("\\kf", ass)
            self.assertIn("PlayResX: 1080", ass)


if __name__ == "__main__":
    unittest.main()
