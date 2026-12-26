#!/usr/bin/env python3
"""
Stage 05 — Gemini TTS (PT-BR / EN) + Word-Level Timestamp Alignment.
- Synthesizes narration serially (concurrency=1) with `gemini-3.8-flash-tts` (`v1beta`)
  or `gemini-3.8-flash-lite-tts`
- Aligns word timestamps with `gemini-transcribe-1` (`v1beta`, `verbatim` + `word`),
  strictly slicing `word_info` offsets as UTF-8 bytes
- Includes clean fallback word-timing estimation if transcription timestamps are unavailable
- Outputs: `voiceover.wav` (48 kHz mono), `words.json`, and `captions.srt`
"""

from __future__ import annotations

import argparse
import base64
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ffmpeg_safe import ffprobe_json, run_ffmpeg
from gemini_client import CostLedger, UNIT_COSTS_USD, make_client, wait_file_active


def _format_srt_ts(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def words_to_srt(words: list[dict[str, Any]], max_words_per_cue: int = 4) -> str:
    lines: list[str] = []
    idx = 1
    for i in range(0, len(words), max_words_per_cue):
        chunk = words[i : i + max_words_per_cue]
        if not chunk:
            continue
        start = float(chunk[0]["start"])
        end = max(start + 0.15, float(chunk[-1]["end"]))
        text = " ".join(str(w["word"]).strip() for w in chunk).strip()
        lines.append(f"{idx}\n{_format_srt_ts(start)} --> {_format_srt_ts(end)}\n{text}\n")
        idx += 1
    return "\n".join(lines)


def synthesize_tts(
    script_text: str,
    raw_wav_path: Path,
    *,
    model: str = "gemini-3.8-flash-tts",
    voice: str = "Kore",
    language: str = "pt-BR",
    style: str = "confident, crisp editorial documentary narrator, lively cadence",
    ledger: CostLedger | None = None,
) -> Path:
    client = make_client(beta=True, timeout_ms=240_000)
    interaction = client.interactions.create(
        model=model,
        input=[
            {
                "type": "user_input",
                "content": [
                    {
                        "type": "text",
                        "text": script_text,
                        "annotations": [
                            {
                                "type": "speech_metadata",
                                "style": f"Brazilian Portuguese ({language}), {style}" if language else style,
                            }
                        ],
                    }
                ],
            }
        ],
        response_format={"type": "audio"},
        generation_config={"speech_config": [{"voice": voice}]},
    )
    aud = getattr(interaction, "output_audio", None)
    if not aud or not getattr(aud, "data", None):
        raise RuntimeError(f"TTS {model} returned no audio.")

    tmp = raw_wav_path.with_suffix(".raw.wav")
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_bytes(base64.b64decode(aud.data))
    # Resample cleanly to 48 kHz mono PCM16
    run_ffmpeg(["-y", "-i", str(tmp), "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", str(raw_wav_path)])
    tmp.unlink(missing_ok=True)

    meta = ffprobe_json(raw_wav_path)
    dur_min = float(meta.get("format", {}).get("duration") or 0.0) / 60.0
    if ledger:
        rate = UNIT_COSTS_USD.get(f"{model}_min", 0.027)
        ledger.record(stage="tts", model=model, estimated_usd=dur_min * rate, units={"minutes": round(dur_min, 3)})
    return raw_wav_path


def _parse_time_val(val: Any) -> float:
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, str):
        return float(val.rstrip("s"))
    return 0.0


def align_words_gemini(
    wav_path: Path,
    *,
    language: str = "pt-BR",
    custom_vocabulary: list[str] | None = None,
    ledger: CostLedger | None = None,
) -> list[dict[str, Any]]:
    client = make_client(beta=True, timeout_ms=240_000)
    up = client.files.upload(file=str(wav_path))
    up = wait_file_active(client, up)

    tcfg: dict[str, Any] = {
        "mode": {"type": "verbatim", "timestamp_granularities": ["word"]},
        "language_codes": [language],
    }
    if custom_vocabulary:
        tcfg["custom_vocabulary"] = custom_vocabulary[:1000]

    tr = client.interactions.create(
        model="gemini-transcribe-1",
        input=[{"type": "audio", "uri": up.uri, "mime_type": up.mime_type or "audio/wav"}],
        generation_config={"transcription_config": tcfg},
    )

    words: list[dict[str, Any]] = []
    for step in getattr(tr, "steps", None) or []:
        if getattr(step, "type", "") != "model_output":
            continue
        for item in getattr(step, "content", None) or []:
            text_str = getattr(item, "text", None) or ""
            text_bytes = text_str.encode("utf-8")
            annotations = getattr(item, "annotations", None) or []
            for ann in annotations:
                ann_d = ann.model_dump() if hasattr(ann, "model_dump") else (ann if isinstance(ann, dict) else {})
                if ann_d.get("type") == "word_info":
                    w_list = [ann_d]
                else:
                    w_list = ann_d.get("word_info") or ann_d.get("words") or []
                for wi in w_list:
                    start_t = _parse_time_val(wi.get("start_offset") or wi.get("start_time") or 0)
                    end_t = _parse_time_val(wi.get("end_offset") or wi.get("end_time") or start_t + 0.2)
                    word_txt = str(wi.get("text") or wi.get("word") or "")
                    if not word_txt and "start_index" in wi and "end_index" in wi:
                        # UTF-8 byte offset slicing!
                        word_txt = text_bytes[int(wi["start_index"]) : int(wi["end_index"])].decode("utf-8", errors="ignore")
                    word_txt = word_txt.strip()
                    if word_txt:
                        words.append({"word": word_txt, "start": round(start_t, 3), "end": round(end_t, 3)})

    if ledger:
        meta = ffprobe_json(wav_path)
        dur_min = float(meta.get("format", {}).get("duration") or 0.0) / 60.0
        ledger.record(stage="transcribe", model="gemini-transcribe-1", estimated_usd=dur_min * 0.0032, units={"minutes": round(dur_min, 3)})
    return words


def fallback_even_words(script_text: str, duration_s: float) -> list[dict[str, Any]]:
    tokens = [w for w in script_text.split() if w.strip()]
    if not tokens:
        return []
    weights = [max(2, len(w)) for w in tokens]
    total_w = float(sum(weights))
    t = 0.08
    usable = max(0.5, duration_s - 0.16)
    out = []
    for tok, w in zip(tokens, weights):
        dt = usable * (w / total_w)
        out.append({"word": tok, "start": round(t, 3), "end": round(t + dt, 3)})
        t += dt
    return out


def main() -> int:
    p = argparse.ArgumentParser(description="Synthesize Gemini TTS and extract word-level timestamps")
    p.add_argument("script_or_json", help="Plain text script file or beatsheet.json")
    p.add_argument("-o", "--out-dir", required=True)
    p.add_argument("--model", default="gemini-3.8-flash-tts")
    p.add_argument("--voice", default="Kore")
    p.add_argument("--language", default="pt-BR")
    p.add_argument("--style", default="confident, crisp editorial documentary narrator")
    p.add_argument("--skip-transcribe", action="store_true")
    p.add_argument("--ledger", default=None)
    args = p.parse_args()

    src = Path(args.script_or_json)
    raw = src.read_text(encoding="utf-8")
    if src.suffix.lower() == ".json":
        script_text = json.loads(raw).get("narration_script", "")
    else:
        script_text = raw.strip()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    wav_path = out_dir / "voiceover.wav"
    ledger = CostLedger(args.ledger) if args.ledger else None

    synthesize_tts(script_text, wav_path, model=args.model, voice=args.voice, language=args.language, style=args.style, ledger=ledger)
    dur_s = float(ffprobe_json(wav_path).get("format", {}).get("duration") or 0.0)

    words: list[dict[str, Any]] = []
    alignment_source = "fallback_even"
    if not args.skip_transcribe:
        try:
            words = align_words_gemini(wav_path, language=args.language, ledger=ledger)
            if words:
                alignment_source = "gemini-transcribe-1"
        except Exception as exc:
            print(f"[tts_and_align] Transcribe fallback triggered: {exc}", file=sys.stderr)
    if not words:
        words = fallback_even_words(script_text, dur_s)

    (out_dir / "words.json").write_text(
        json.dumps({"duration_s": round(dur_s, 3), "alignment_source": alignment_source, "words": words}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (out_dir / "captions.srt").write_text(words_to_srt(words), encoding="utf-8")
    print(f"[tts_and_align] Ready: {wav_path} ({dur_s:.2f}s), {len(words)} aligned words ({alignment_source})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
