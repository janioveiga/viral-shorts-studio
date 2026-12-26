#!/usr/bin/env python3
"""
Stage 08 — Automated Visual QA Gate (2-Stage Gemini Check).
- Stage 1: `gemini-decision-2` (`v1beta`, 0 output tokens, ultra_high image resolution, ~USD 0.0002/sheet)
  evaluates contact sheets against concrete anti-slop / visual defect yes-no questions.
- Stage 2 (only if Stage 1 fails or --force-explain): calls `gemini-helium` to pinpoint exact tile fixes.
"""

from __future__ import annotations

import argparse
import base64
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gemini_client import CostLedger, make_client

GATE_QUESTIONS = {
    "gate1": {
        "no_opaque_boxes": {"type": "noul", "instructions": "Are all transparent cutout tiles free of ugly solid rectangular background boxes?"},
        "no_halos": {"type": "noul", "instructions": "Are the object cutouts free of thick white/grey halo fringes or chopped-off heads/limbs?"},
        "legible_assets": {"type": "noul", "instructions": "Are all visible props, Polaroids, and text free of garbled AI gibberish?"},
    },
    "gate2": {
        "no_slide_slop": {"type": "noul", "instructions": "Does this contact sheet look like dynamic editorial motion graphics rather than boring PowerPoint slides or text walls?"},
        "safe_margins": {"type": "noul", "instructions": "Do titles, HUD badges, and captions avoid being clipped at the edges or buried in the bottom 20% UI danger zone?"},
        "high_contrast": {"type": "noul", "instructions": "Is the on-screen text crisp, properly spelled, and high-contrast against its background?"},
    },
    "gate3": {
        "no_blank_or_glitched_frames": {"type": "noul", "instructions": "Are all frames free of blank black screens, broken WebGL renders, or severe visual corruption?"},
        "visual_variety": {"type": "noul", "instructions": "Does the sequence show real motion, progression, and visual change across frames rather than a static image slideshow?"},
        "clean_typography": {"type": "noul", "instructions": "Are subtitles and titles legible, centered, and free of overlapping text collisions?"},
    },
}


def run_qa(
    image_path: Path,
    gate: str = "gate3",
    threshold: float = 0.65,
    force_explain: bool = False,
    ledger_path: Path | None = None,
) -> dict[str, Any]:
    client = make_client(beta=True, timeout_ms=120_000)
    ledger = CostLedger(ledger_path) if ledger_path else None
    mime = "image/png" if image_path.suffix.lower() == ".png" else "image/jpeg"
    b64 = base64.b64encode(image_path.read_bytes()).decode("utf-8")

    questions = GATE_QUESTIONS[gate]
    dec = client.decisions.create(
        model="gemini-decision-2",
        input=[{"type": "image", "mime_type": mime, "data": b64, "resolution": "ultra_high"}],
        questions=questions,
    )

    scores: dict[str, dict[str, float]] = {}
    failed: list[str] = []
    for qid, ans in dec.answers.items():
        p_yes = round(float(ans.noul), 3)
        conf = round(float(ans.confidence), 3)
        scores[qid] = {"p_yes": p_yes, "confidence": conf}
        if p_yes < threshold:
            failed.append(qid)

    if ledger:
        ledger.record(stage=f"qa_{gate}", model="gemini-decision-2", estimated_usd=0.00025, units={"sheets": 1})

    diagnosis = None
    if failed or force_explain:
        c_v1 = make_client(beta=False, timeout_ms=120_000)
        prompt = (
            f"Inspect this {gate} contact sheet. Failed checks: {failed}. "
            "List exact tile numbers/positions and concrete visual fixes in concise bullet points."
        )
        it = c_v1.interactions.create(
            model="gemini-helium",
            input=[{"type": "image", "mime_type": mime, "data": b64}, {"type": "text", "text": prompt}],
        )
        diagnosis = (it.output_text or "").strip()
        if ledger:
            ledger.record(stage=f"qa_{gate}_explain", model="gemini-helium", estimated_usd=0.002, units={"sheets": 1})

    return {
        "gate": gate,
        "image": str(image_path),
        "verdict": "PASS" if not failed else "FAIL",
        "threshold": threshold,
        "scores": scores,
        "failed_checks": failed,
        "diagnosis": diagnosis,
    }


def main() -> int:
    p = argparse.ArgumentParser(description="2-Stage Gemini Visual QA Gate (Decision-2 + Helium)")
    p.add_argument("image")
    p.add_argument("--gate", choices=["gate1", "gate2", "gate3"], default="gate3")
    p.add_argument("--threshold", type=float, default=0.65)
    p.add_argument("--force-explain", action="store_true")
    p.add_argument("--ledger", default=None)
    p.add_argument("-o", "--output", default=None)
    args = p.parse_args()

    res = run_qa(Path(args.image), gate=args.gate, threshold=args.threshold, force_explain=args.force_explain, ledger_path=Path(args.ledger) if args.ledger else None)
    txt = json.dumps(res, indent=2, ensure_ascii=False)
    if args.output:
        Path(args.output).write_text(txt, encoding="utf-8")
    print(txt)
    return 0 if res["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
