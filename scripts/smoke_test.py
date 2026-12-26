#!/usr/bin/env python3
"""
Phase 0 Smoke Test for Viral Shorts Studio.
Validates:
  1. Linux environment (CPU, RAM, ffmpeg, ffprobe, fonts, Node, HyperFrames)
  2. Gemini API key mode (AI Studio vs Vertex AI Express) + live checks for
     gemini-helium, gemini-3.8-flash-tts (PT-BR), gemini-transcribe-1,
     gemini-nano-banana-3 (transparent RGBA), gemini-decision-2, and lyria
  3. HyperFrames headless 9:16 2D render + Three.js WebGL (SwiftShader) 3D render benchmark
Never prints API keys.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from ffmpeg_safe import ffprobe_json, run_ffmpeg
from gemini_client import load_api_key
from google import genai


def check_system() -> dict[str, Any]:
    info: dict[str, Any] = {
        "cpu_count": os.cpu_count(),
        "ffmpeg": shutil.which("ffmpeg"),
        "ffprobe": shutil.which("ffprobe"),
        "node": shutil.which("node"),
        "npx": shutil.which("npx"),
    }
    try:
        mem_line = [l for l in Path("/proc/meminfo").read_text().splitlines() if l.startswith("MemTotal:")][0]
        info["ram_gb"] = round(int(mem_line.split()[1]) / (1024 * 1024), 2)
    except Exception:
        info["ram_gb"] = None
    return info


def test_gemini_api(out_dir: Path, run_paid: bool = True) -> dict[str, Any]:
    res: dict[str, Any] = {"key_present": False, "auth_mode": None, "checks": {}}
    try:
        key = load_api_key()
        res["key_present"] = True
        res["key_prefix"] = key[:3] + "***"
    except Exception as exc:
        res["error"] = str(exc)
        return res

    # Probe auth mode: standard Gemini Developer API vs Vertex AI Express
    fast_retry = {"attempts": 2, "initial_delay": 1.0, "max_delay": 4.0, "http_status_codes": [500, 502, 503, 504]}
    clients_to_try = [
        ("developer_api", lambda beta: genai.Client(api_key=key, http_options={"api_version": "v1beta", "timeout": 90_000, "retry_options": fast_retry} if beta else {"timeout": 90_000, "retry_options": fast_retry})),
        ("vertex_express", lambda beta: genai.Client(vertexai=True, api_key=key)),
    ]

    working_mode = None
    working_factory = None
    for mode_name, factory in clients_to_try:
        try:
            c = factory(False)
            t0 = time.time()
            # Try Interactions API first, then generate_content fallback
            try:
                it = c.interactions.create(model="gemini-helium", input="Responda apenas: OK")
                txt = (it.output_text or "").strip()
                res["checks"]["text_interactions_helium"] = {
                    "ok": True, "mode": mode_name, "latency_s": round(time.time() - t0, 2), "sample": txt[:40]
                }
                working_mode = mode_name
                working_factory = factory
                break
            except Exception as e1:
                res["checks"][f"text_interactions_{mode_name}"] = {"ok": False, "error": str(e1)[:240]}
                # Try models.generate_content as fallback probe
                for m in ("gemini-helium", "gemini-3.5-flash-lite", "gemini-4-neon"):
                    try:
                        r = c.models.generate_content(model=m, contents="Responda apenas: OK")
                        res["checks"][f"generate_content_{mode_name}_{m}"] = {
                            "ok": True, "latency_s": round(time.time() - t0, 2), "sample": (r.text or "").strip()[:40]
                        }
                        working_mode = mode_name
                        working_factory = factory
                        break
                    except Exception as e2:
                        res["checks"][f"generate_content_{mode_name}_{m}"] = {"ok": False, "error": str(e2)[:240]}
                if working_mode:
                    break
        except Exception as exc:
            res["checks"][f"init_{mode_name}"] = {"ok": False, "error": str(exc)[:240]}

    res["auth_mode"] = working_mode
    if not working_factory or not run_paid:
        return res

    c_beta = working_factory(True)

    # Check TTS PT-BR (gemini-3.8-flash-tts)
    try:
        t0 = time.time()
        tts = c_beta.interactions.create(
            model="gemini-3.8-flash-tts",
            input=[{
                "type": "user_input",
                "content": [{
                    "type": "text",
                    "text": "Olha só como esse teste de áudio em português brasileiro funciona no estúdio.",
                    "annotations": [{"type": "speech_metadata", "style": "Brazilian Portuguese (pt-BR), confident energetic documentary narrator"}],
                }],
            }],
            response_format={"type": "audio"},
            generation_config={"speech_config": [{"voice": "Kore"}]},
        )
        aud = getattr(tts, "output_audio", None)
        if aud and getattr(aud, "data", None):
            wav_p = out_dir / "smoke_tts.wav"
            wav_p.write_bytes(base64.b64decode(aud.data))
            res["checks"]["tts_3_8_ptbr"] = {
                "ok": True, "latency_s": round(time.time() - t0, 2), "mime": aud.mime_type, "bytes": wav_p.stat().st_size
            }
        else:
            res["checks"]["tts_3_8_ptbr"] = {"ok": False, "error": "No output_audio returned"}
    except Exception as exc:
        res["checks"]["tts_3_8_ptbr"] = {"ok": False, "error": str(exc)[:300]}

    # Check Transcribe 1 on generated TTS (if present)
    wav_p = out_dir / "smoke_tts.wav"
    if wav_p.exists():
        try:
            t0 = time.time()
            up = c_beta.files.upload(file=str(wav_p))
            tr = c_beta.interactions.create(
                model="gemini-transcribe-1",
                input=[{"type": "audio", "uri": up.uri, "mime_type": up.mime_type or "audio/wav"}],
                generation_config={
                    "transcription_config": {
                        "mode": {"type": "verbatim", "timestamp_granularities": ["word"]},
                        "language_codes": ["pt-BR"],
                    }
                },
            )
            res["checks"]["transcribe_1"] = {
                "ok": True, "latency_s": round(time.time() - t0, 2), "text": (tr.output_text or "")[:120]
            }
        except Exception as exc:
            res["checks"]["transcribe_1"] = {"ok": False, "error": str(exc)[:300]}

    # Check Nano Banana 3 transparent RGBA PNG (1K for cheap smoke test)
    try:
        t0 = time.time()
        img_resp = c_beta.interactions.create(
            model="gemini-nano-banana-3",
            input="A sleek glowing neon-violet minimalist 3D chess pawn icon, crisp studio edges, isolated with no drop shadow.",
            response_modalities=["text", "image"],
            generation_config={"thinking_level": "medium"},
            response_format={
                "type": "image",
                "background": "transparent",
                "mime_type": "image/png",
                "aspect_ratio": "1:1",
                "image_size": "1K",
            },
        )
        img = getattr(img_resp, "output_image", None)
        if img and getattr(img, "data", None):
            img_p = out_dir / "smoke_nb3_rgba.png"
            img_p.write_bytes(base64.b64decode(img.data))
            from PIL import Image
            pil_im = Image.open(img_p)
            res["checks"]["nano_banana_3_rgba"] = {
                "ok": True, "latency_s": round(time.time() - t0, 2), "mode": pil_im.mode, "size": list(pil_im.size)
            }
        else:
            res["checks"]["nano_banana_3_rgba"] = {"ok": False, "error": "No output_image returned"}
    except Exception as exc:
        res["checks"]["nano_banana_3_rgba"] = {"ok": False, "error": str(exc)[:300]}

    # Check Decision 2 on generated image
    img_p = out_dir / "smoke_nb3_rgba.png"
    if img_p.exists():
        try:
            t0 = time.time()
            b64 = base64.b64encode(img_p.read_bytes()).decode("utf-8")
            dec = c_beta.decisions.create(
                model="gemini-decision-2",
                input=[{"type": "image", "mime_type": "image/png", "data": b64, "resolution": "ultra_high"}],
                questions={"clean_object": {"type": "noul", "instructions": "Is there a clean centered icon with no garbled text?"}},
            )
            ans = dec.answers["clean_object"]
            res["checks"]["decision_2"] = {
                "ok": True, "latency_s": round(time.time() - t0, 2), "noul": round(float(ans.noul), 3), "confidence": round(float(ans.confidence), 3)
            }
        except Exception as exc:
            res["checks"]["decision_2"] = {"ok": False, "error": str(exc)[:300]}

    return res


def test_hyperframes_and_threejs(out_dir: Path) -> dict[str, Any]:
    """Render a 3s 9:16 Three.js + HTML HUD test via HyperFrames to verify headless WebGL on CPU."""
    proj = out_dir / "hf_3d_smoke"
    proj.mkdir(parents=True, exist_ok=True)
    vendor_src = SCRIPT_DIR.parent / "references" / "templates" / "hyperframes-9x16" / "vendor"
    for lib in ("three.min.js", "gsap.min.js"):
        dst = proj / lib
        if not dst.exists():
            if (vendor_src / lib).exists():
                shutil.copy2(vendor_src / lib, dst)
            else:
                import requests
                url = (
                    "https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.min.js"
                    if lib == "three.min.js"
                    else "https://cdn.jsdelivr.net/npm/gsap@3.12.7/dist/gsap.min.js"
                )
                r = requests.get(url, timeout=30)
                r.raise_for_status()
                dst.write_bytes(r.content)

    html = """<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8"/>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { width: 720px; height: 1280px; overflow: hidden; background: #070614; font-family: 'Inter', 'DejaVu Sans', sans-serif; color: #fff; }
  #root { position: relative; width: 720px; height: 1280px; }
  canvas { position: absolute; inset: 0; width: 720px; height: 1280px; display: block; }
  .hud-top { position: absolute; top: 120px; left: 48px; right: 48px; text-align: center; }
  .hud-top h1 { font-size: 56px; font-weight: 900; letter-spacing: -1px; text-transform: uppercase; }
  .hud-top h1 span { color: #5ef2b5; text-shadow: 0 0 24px rgba(94,242,181,0.55); }
  .pill { position: absolute; left: 50%; top: 58%; transform: translate(-50%, -50%); padding: 10px 22px; border-radius: 999px; background: rgba(18,14,38,0.86); border: 2px solid #a855f7; font-size: 26px; font-weight: 800; box-shadow: 0 0 28px rgba(168,85,247,0.45); }
  .sub { position: absolute; bottom: 250px; left: 56px; right: 56px; text-align: center; font-size: 36px; font-weight: 800; text-shadow: 0 4px 16px rgba(0,0,0,0.9); }
  .sub em { font-style: normal; color: #c084fc; }
</style>
<script src="./gsap.min.js"></script>
<script src="./three.min.js"></script>
</head>
<body>
<div id="root" data-composition-id="smoke-3d" data-width="720" data-height="1280" data-fps="30" data-duration="3">
  <canvas id="gl"></canvas>
  <div class="hud-top"><h1>A CONTA <span>TÁ CERTA</span></h1></div>
  <div class="pill" id="badge">VOCÊ · 720</div>
  <div class="sub">3D em código <em>sem GPU</em>.</div>
</div>
<script>
(function(){
  const canvas = document.getElementById('gl');
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false, preserveDrawingBuffer: true });
  renderer.setSize(720, 1280, false);
  renderer.setClearColor(0x070614, 1);

  const scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(0x070614, 0.045);

  const camera = new THREE.PerspectiveCamera(45, 720/1280, 0.1, 100);
  camera.position.set(0, 3.2, 9.5);
  camera.lookAt(0, 1.2, 0);

  const grid = new THREE.GridHelper(30, 30, 0xa855f7, 0x3b1d6e);
  scene.add(grid);

  scene.add(new THREE.AmbientLight(0x8866cc, 1.1));
  const key = new THREE.PointLight(0x5ef2b5, 3.5, 30); key.position.set(4, 6, 5); scene.add(key);
  const rim = new THREE.PointLight(0xc084fc, 4.0, 30); rim.position.set(-4, 4, -3); scene.add(rim);

  const pawnGroup = new THREE.Group();
  const pawnMat = new THREE.MeshStandardMaterial({ color: 0xf8fafc, emissive: 0x38bdf8, emissiveIntensity: 0.25, roughness: 0.25, metalness: 0.4 });
  const base = new THREE.Mesh(new THREE.CylinderGeometry(0.65, 0.85, 0.4, 24), pawnMat); base.position.y = 0.2;
  const body = new THREE.Mesh(new THREE.ConeGeometry(0.55, 1.7, 24), pawnMat); body.position.y = 1.2;
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.45, 24, 24), pawnMat); head.position.y = 2.25;
  pawnGroup.add(base, body, head);
  pawnGroup.position.set(0, 0, 2.5);
  scene.add(pawnGroup);

  const archMat = new THREE.MeshStandardMaterial({ color: 0x2e1065, emissive: 0x7e22ce, emissiveIntensity: 0.35, roughness: 0.35, metalness: 0.6 });
  const colL = new THREE.Mesh(new THREE.BoxGeometry(0.6, 3.4, 0.6), archMat); colL.position.set(-1.6, 1.7, -3.5);
  const colR = new THREE.Mesh(new THREE.BoxGeometry(0.6, 3.4, 0.6), archMat); colR.position.set(1.6, 1.7, -3.5);
  const topB = new THREE.Mesh(new THREE.BoxGeometry(4.2, 0.7, 0.8), archMat); topB.position.set(0, 3.6, -3.5);
  scene.add(colL, colR, topB);

  function drawAt(t) {
    const p = Math.max(0, Math.min(1, t / 3.0));
    const ease = 1 - Math.pow(1 - p, 3);
    pawnGroup.position.z = 3.2 - ease * 3.8;
    pawnGroup.rotation.y = p * Math.PI * 1.2;
    camera.position.z = 9.5 - ease * 2.2;
    camera.position.y = 3.2 - ease * 0.4;
    camera.lookAt(0, 1.3, -0.5);
    renderer.render(scene, camera);
  }

  const clock = { t: 0 };
  const tl = gsap.timeline({ paused: true });
  tl.to(clock, { t: 3.0, duration: 3.0, ease: "none", onUpdate: () => drawAt(clock.t) }, 0);
  tl.fromTo("#badge", { y: 80, scale: 0.7 }, { y: 0, scale: 1.0, duration: 0.45, ease: "power4.out" }, 0.1);
  drawAt(0);
  window.__timelines = window.__timelines || {};
  window.__timelines["smoke-3d"] = tl;
})();
</script>
</body>
</html>
"""
    (proj / "index.html").write_text(html, encoding="utf-8")

    env = os.environ.copy()
    env["HYPERFRAMES_NO_TELEMETRY"] = "1"
    env["ORT_DISABLE_TELEMETRY"] = "1"

    lint = subprocess.run(
        ["npx", "-y", "hyperframes", "lint", str(proj)],
        capture_output=True, text=True, env=env, timeout=120
    )
    out_mp4 = out_dir / "smoke_3d_threejs.mp4"
    t0 = time.time()
    render = subprocess.run(
        ["npx", "-y", "hyperframes", "render", str(proj), "--output", str(out_mp4), "--no-low-memory-mode", "--workers", "2"],
        capture_output=True, text=True, env=env, timeout=240
    )
    elapsed = round(time.time() - t0, 2)

    snap_ok = False
    if out_mp4.exists():
        # Verify frame is not blank black
        frame_p = out_dir / "smoke_3d_mid.jpg"
        run_ffmpeg(["-y", "-ss", "1.5", "-i", str(out_mp4), "-frames:v", "1", str(frame_p)], check=False)
        if frame_p.exists():
            import numpy as np
            from PIL import Image
            arr = np.array(Image.open(frame_p).convert("RGB"))
            snap_ok = float(arr.std()) > 12.0
            meta = ffprobe_json(out_mp4)
        else:
            meta = {}
    else:
        meta = {}

    return {
        "lint_rc": lint.returncode,
        "lint_tail": (lint.stdout + lint.stderr)[-400:],
        "render_rc": render.returncode,
        "render_seconds": elapsed,
        "render_tail": (render.stdout + render.stderr)[-500:],
        "mp4_exists": out_mp4.exists(),
        "mp4_bytes": out_mp4.stat().st_size if out_mp4.exists() else 0,
        "non_blank_frame": snap_ok,
        "streams": len(meta.get("streams", [])),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Viral Shorts Studio Phase 0 Smoke Test")
    ap.add_argument("-o", "--out-dir", default="/tmp/vss_smoke_test")
    ap.add_argument("--skip-paid", action="store_true")
    ap.add_argument("--skip-render", action="store_true")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    report: dict[str, Any] = {"system": check_system()}
    report["gemini"] = test_gemini_api(out_dir, run_paid=not args.skip_paid)
    if not args.skip_render:
        report["hyperframes_threejs"] = test_hyperframes_and_threejs(out_dir)

    report_path = out_dir / "smoke_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
