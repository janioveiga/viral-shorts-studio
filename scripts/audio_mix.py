#!/usr/bin/env python3
"""
Stage 05 — Broadcast 48 kHz Audio Mixer (`-14 LUFS`, `-1 dBTP`).
Mixes Voiceover + sidechain-ducked Music + Procedural Foley SFX (never runs loudnorm on short SFX!),
runs two-pass loudnorm on the master mix, and resamples cleanly back to 48000 Hz stereo.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ffmpeg_safe import measure_loudness, run_ffmpeg


def mix_broadcast_audio(
    output_wav: Path,
    *,
    voiceover: Path | None = None,
    music: Path | None = None,
    foley: Path | None = None,
    duration_s: float | None = None,
    music_gain_db: float = -16.0,
    foley_gain_db: float = -7.0,
    target_lufs: float = -14.0,
    target_tp: float = -1.5,
) -> dict:
    inputs: list[str] = []
    filters: list[str] = []
    mix_labels: list[str] = []
    idx = 0

    vo_idx = None
    if voiceover and voiceover.exists():
        inputs += ["-i", str(voiceover)]
        vo_idx = idx
        filters.append(f"[{idx}:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,highpass=f=75[vo_raw]")
        if music and music.exists():
            filters.append("[vo_raw]asplit=2[vo_main][vo_sc]")
        else:
            filters.append("[vo_raw]acopy[vo_main]")
        mix_labels.append("[vo_main]")
        idx += 1

    if music and music.exists():
        inputs += ["-stream_loop", "-1", "-i", str(music)]
        m_pre = f"[{idx}:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume={music_gain_db}dB"
        if duration_s:
            fade_out = max(0.0, duration_s - 0.8)
            m_pre += f",atrim=0:{duration_s:.3f},afade=t=in:st=0:d=0.35,afade=t=out:st={fade_out:.3f}:d=0.8"
        if vo_idx is not None:
            filters.append(f"{m_pre}[mus_pre]")
            filters.append("[mus_pre][vo_sc]sidechaincompress=threshold=0.025:ratio=6:attack=15:release=220:makeup=1[mus_duck]")
            mix_labels.append("[mus_duck]")
        else:
            filters.append(f"{m_pre}[mus_duck]")
            mix_labels.append("[mus_duck]")
        idx += 1

    if foley and foley.exists():
        inputs += ["-i", str(foley)]
        filters.append(f"[{idx}:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume={foley_gain_db}dB[sfx_in]")
        mix_labels.append("[sfx_in]")
        idx += 1

    if not mix_labels:
        raise ValueError("Provide at least one audio input (--vo, --music, or --foley).")

    if len(mix_labels) == 1:
        filters.append(f"{mix_labels[0]}acopy[mixed]")
    else:
        filters.append(f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=longest:dropout_transition=0:normalize=0[mixed]")

    pre_wav = output_wav.with_suffix(".premix.wav")
    pre_wav.parent.mkdir(parents=True, exist_ok=True)
    trim_args = ["-t", f"{duration_s:.3f}"] if duration_s else []
    run_ffmpeg([
        "-y", *inputs,
        "-filter_complex", ";".join(filters),
        "-map", "[mixed]", *trim_args,
        "-c:a", "pcm_f32le", "-ar", "48000",
        str(pre_wav),
    ])

    # Two-pass loudnorm (only on master mix, followed by mandatory -ar 48000 resample!)
    stats = measure_loudness(pre_wav)
    if stats.get("input_i") is not None and stats.get("input_tp") is not None:
        ln = (
            f"loudnorm=I={target_lufs}:TP={target_tp}:LRA=11:"
            f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
            f"measured_LRA={stats['input_lra'] or 7.0}:measured_thresh={stats['input_thresh'] or -24.0}:"
            f"offset={stats['target_offset'] or 0.0}:linear=true:print_format=summary"
        )
    else:
        ln = f"loudnorm=I={target_lufs}:TP={target_tp}:LRA=11"

    run_ffmpeg([
        "-y", "-i", str(pre_wav),
        "-af", f"{ln},aresample=48000",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
        str(output_wav),
    ])
    pre_wav.unlink(missing_ok=True)
    final_stats = measure_loudness(output_wav)
    print(f"[audio_mix] Master mix ready -> {output_wav} (I={final_stats.get('input_i')} LUFS, TP={final_stats.get('input_tp')} dBTP)")
    return final_stats


def main() -> int:
    p = argparse.ArgumentParser(description="Broadcast 48kHz audio mixer (-14 LUFS / -1 dBTP)")
    p.add_argument("output_wav")
    p.add_argument("--vo", default=None)
    p.add_argument("--music", default=None)
    p.add_argument("--foley", default=None)
    p.add_argument("--duration", type=float, default=None)
    p.add_argument("--music-db", type=float, default=-16.0)
    p.add_argument("--foley-db", type=float, default=-7.0)
    args = p.parse_args()
    mix_broadcast_audio(
        Path(args.output_wav),
        voiceover=Path(args.vo) if args.vo else None,
        music=Path(args.music) if args.music else None,
        foley=Path(args.foley) if args.foley else None,
        duration_s=args.duration,
        music_gain_db=args.music_db,
        foley_gain_db=args.foley_db,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
