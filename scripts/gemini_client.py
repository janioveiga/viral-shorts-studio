#!/usr/bin/env python3
"""
Unified Gemini API client for Viral Shorts Studio (`google-genai >= 3.8.0`).
- Resolves API key cleanly from GEMINI_API_KEY, GOOGLE_API_KEY, or ~/.config/viral-shorts-studio/.env
- Routes v1 vs v1beta automatically per model/surface
- Logs estimated & observed spend into cost_ledger.json
- Never prints or logs secret key values
"""

from __future__ import annotations

import base64
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from google import genai

DEFAULT_ENV_PATH = Path.home() / ".config" / "viral-shorts-studio" / ".env"

# Reference unit costs (USD, post-2027-01-01 baseline from research dossier)
UNIT_COSTS_USD = {
    "gemini-helium_in_1m": 0.15,
    "gemini-helium_out_1m": 0.60,
    "gemini-4-neon_in_1m": 0.50,
    "gemini-4-neon_out_1m": 2.00,
    "gemini-3.5-flash-lite_in_1m": 0.03,
    "gemini-3.5-flash-lite_out_1m": 0.12,
    "gemini-nano-banana-3_1K": 0.0336,
    "gemini-nano-banana-3_2K": 0.0504,
    "gemini-nano-banana-3_4K": 0.0840,
    "gemini-nano-banana-2.1_2K": 0.0336,
    "gemini-3.8-flash-tts_min": 0.027,
    "gemini-3.8-flash-lite-tts_min": 0.018,
    "gemini-transcribe-1_min": 0.0032,
    "lyria-4_song": 0.10,
    "lyria-3.5_song": 0.08,
    "lyria-3-clip-preview_song": 0.04,
    "gemini-omni-1.2-flash_sec_720p": 0.07,
    "gemini-omni-1.2-flash_sec_1080p": 0.104,
    "gemini-decision-2_in_1m": 0.10,
}


def load_api_key(env_path: Path | None = None) -> str:
    """Resolve Gemini API key without logging its value. Prefers GEMINI_API_KEY."""
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if key:
        return key.strip()

    candidate = env_path or DEFAULT_ENV_PATH
    if candidate.exists():
        for line in candidate.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k in ("GEMINI_API_KEY", "GOOGLE_API_KEY") and v:
                return v

    raise RuntimeError(
        "Gemini API key not found. Export GEMINI_API_KEY or save it in "
        f"{DEFAULT_ENV_PATH} (chmod 600)."
    )


def make_client(*, beta: bool = False, timeout_ms: int = 120_000, max_attempts: int = 2) -> genai.Client:
    """Create a google-genai client routed to v1 or v1beta with bounded retries (no 429 hang)."""
    api_key = load_api_key()
    http_opts: dict[str, Any] = {
        "timeout": timeout_ms,
        "retry_options": {
            "attempts": max_attempts,
            "initial_delay": 1.0,
            "max_delay": 5.0,
            "http_status_codes": [500, 502, 503, 504],
        },
    }
    if beta:
        http_opts["api_version"] = "v1beta"
    return genai.Client(api_key=api_key, http_options=http_opts)


class CostLedger:
    """Append-only JSON ledger tracking per-call estimated spend and soft cap."""

    def __init__(self, path: Path | str | None = None, soft_cap_usd: float = 1.00):
        self.path = Path(path) if path else None
        self.soft_cap_usd = soft_cap_usd
        self.data: dict[str, Any] = {
            "currency": "USD",
            "soft_cap_usd": soft_cap_usd,
            "total_usd": 0.0,
            "entries": [],
        }
        if self.path and self.path.exists():
            try:
                self.data = json.loads(self.path.read_text(encoding="utf-8"))
            except Exception:
                pass

    def record(
        self,
        *,
        stage: str,
        model: str,
        estimated_usd: float,
        units: dict[str, Any] | None = None,
        note: str = "",
    ) -> float:
        entry = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "stage": stage,
            "model": model,
            "estimated_usd": round(float(estimated_usd), 6),
            "units": units or {},
            "note": note,
        }
        self.data.setdefault("entries", []).append(entry)
        self.data["total_usd"] = round(
            sum(float(e.get("estimated_usd", 0.0)) for e in self.data["entries"]), 6
        )
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self.data, indent=2), encoding="utf-8")
        return self.data["total_usd"]

    def check_cap(self, next_est_usd: float = 0.0, allow_override: bool = False) -> None:
        projected = float(self.data.get("total_usd", 0.0)) + float(next_est_usd)
        if not allow_override and projected > self.soft_cap_usd:
            raise RuntimeError(
                f"Projected spend USD {projected:.3f} exceeds soft cap USD {self.soft_cap_usd:.2f}. "
                "Pass --allow-over-cap after user approval."
            )


def generate_text_json(
    prompt: str,
    *,
    model: str = "gemini-helium",
    system_instruction: str | None = None,
    schema: dict[str, Any] | None = None,
    ledger: CostLedger | None = None,
    stage: str = "text",
) -> dict[str, Any] | str:
    """Call Interactions API for text or structured JSON output."""
    client = make_client(beta=False, timeout_ms=180_000)
    kwargs: dict[str, Any] = {"model": model, "input": prompt}
    if system_instruction:
        kwargs["system_instruction"] = system_instruction
    if schema:
        kwargs["response_format"] = schema
    interaction = client.interactions.create(**kwargs)
    text = interaction.output_text or ""

    if ledger:
        usage = getattr(interaction, "usage", None)
        in_tok = int(getattr(usage, "total_input_tokens", 0) or 0)
        out_tok = int(getattr(usage, "total_output_tokens", 0) or 0)
        in_rate = UNIT_COSTS_USD.get(f"{model}_in_1m", 0.15)
        out_rate = UNIT_COSTS_USD.get(f"{model}_out_1m", 0.60)
        est = (in_tok / 1_000_000) * in_rate + (out_tok / 1_000_000) * out_rate
        ledger.record(
            stage=stage,
            model=model,
            estimated_usd=est,
            units={"input_tokens": in_tok, "output_tokens": out_tok},
        )

    if schema:
        cleaned = text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            if cleaned.startswith("json"):
                cleaned = cleaned[4:].strip()
        return json.loads(cleaned)
    return text


def generate_image(
    prompt: str,
    output_path: Path | str,
    *,
    model: str = "gemini-nano-banana-3",
    aspect_ratio: str = "9:16",
    image_size: str = "2K",
    transparent: bool = False,
    thinking_level: str = "medium",
    reference_images: list[Path | str] | None = None,
    ledger: CostLedger | None = None,
    stage: str = "assets",
) -> Path:
    """Generate PNG image using Nano Banana 3 (v1beta for transparent RGBA / lossless PNG)."""
    if thinking_level == "low":
        thinking_level = "medium"

    use_beta = transparent or image_size == "8K" or model == "gemini-nano-banana-3"
    client = make_client(beta=use_beta, timeout_ms=360_000)

    inp: Any
    if reference_images:
        parts: list[dict[str, Any]] = []
        for ref in reference_images[:14]:
            ref_p = Path(ref)
            mime = "image/png" if ref_p.suffix.lower() == ".png" else "image/jpeg"
            parts.append(
                {
                    "type": "image",
                    "mime_type": mime,
                    "data": base64.b64encode(ref_p.read_bytes()).decode("utf-8"),
                }
            )
        parts.append({"type": "text", "text": prompt})
        inp = parts
    else:
        inp = prompt

    resp_fmt: dict[str, Any] = {
        "type": "image",
        "mime_type": "image/png",
        "aspect_ratio": aspect_ratio,
        "image_size": image_size,
    }
    if transparent:
        resp_fmt["background"] = "transparent"

    interaction = client.interactions.create(
        model=model,
        input=inp,
        response_modalities=["text", "image"],
        generation_config={"thinking_level": thinking_level},
        response_format=resp_fmt,
    )
    img = getattr(interaction, "output_image", None)
    if not img or not getattr(img, "data", None):
        raise RuntimeError(f"No image returned by {model}: {getattr(interaction, 'output_text', '')}")

    out_p = Path(output_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_bytes(base64.b64decode(img.data))

    if ledger:
        est = UNIT_COSTS_USD.get(f"{model}_{image_size}", 0.0504)
        ledger.record(
            stage=stage,
            model=model,
            estimated_usd=est,
            units={"image_size": image_size, "transparent": transparent},
        )
    return out_p


def generate_music(
    prompt: str,
    output_path: Path | str,
    *,
    model: str = "lyria-4",
    wav: bool = True,
    ledger: CostLedger | None = None,
    stage: str = "audio",
) -> Path:
    """Generate instrumental music bed with Lyria 4 or Lyria 3 Clip Preview (v1beta)."""
    client = make_client(beta=True, timeout_ms=360_000)
    kwargs: dict[str, Any] = {"model": model, "input": prompt}
    if wav and model == "lyria-4":
        kwargs["response_format"] = {"type": "audio", "mime_type": "audio/wav"}
    interaction = client.interactions.create(**kwargs)
    aud = getattr(interaction, "output_audio", None)
    if not aud or not getattr(aud, "data", None):
        raise RuntimeError(f"No audio returned by {model}")

    out_p = Path(output_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_bytes(base64.b64decode(aud.data))

    if ledger:
        est = UNIT_COSTS_USD.get(f"{model}_song", 0.10)
        ledger.record(stage=stage, model=model, estimated_usd=est, units={"songs": 1})
    return out_p


def wait_file_active(client: genai.Client, uploaded_file: Any, timeout_sec: int = 180) -> Any:
    """Poll Gemini Files API until state is ACTIVE."""
    t0 = time.time()
    cur = uploaded_file
    while True:
        state = str(getattr(cur, "state", "ACTIVE"))
        if "ACTIVE" in state.upper():
            return cur
        if "FAILED" in state.upper():
            raise RuntimeError(f"Uploaded file processing failed: {cur.name}")
        if time.time() - t0 > timeout_sec:
            raise TimeoutError(f"Timed out waiting for file {cur.name} to become ACTIVE")
        time.sleep(2.0)
        cur = client.files.get(name=cur.name)
