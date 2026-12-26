#!/usr/bin/env python3
"""
ROTO STUDIO (Linux CPU Commercial-Safe Edition) — Cutout, Torn-Paper Collage Edges,
Selective Color Pop, 2.5D Telea Background Separation, and Frame-by-Frame Rotoscoping.
Adapted from 99phx/documentary-collage-motion (MIT License, Copyright (c) 2026 Paul Dantas).

Key Linux/Commercial fixes:
- Hard-blocks `bria-rmbg` (CC BY-NC 4.0 non-commercial & OOM risk)
- Defaults to `isnet-general-use` (Apache-2.0) and `u2net_human_seg` (Apache-2.0)
- Runs strictly sequentially on CPUExecutionProvider with memory-safe options
- Uses Linux OFL fonts (no macOS Impact.ttf) and safe FFmpeg stderr draining
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw
from rembg import new_session, remove

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ffmpeg_safe import run_ffmpeg
from font_utils import load_font

BLOCKED_MODELS = {"bria-rmbg", "bria_rmbg"}
ALLOWED_MODELS = {"isnet-general-use", "u2net_human_seg", "u2net", "birefnet-general-lite", "birefnet-general"}
_SESSIONS: dict[str, object] = {}


def get_session(model_name: str = "isnet-general-use"):
    if model_name.lower() in BLOCKED_MODELS:
        raise ValueError(
            f"Model '{model_name}' is blocked (CC BY-NC 4.0 non-commercial). "
            "Use 'isnet-general-use', 'u2net_human_seg', or 'birefnet-general-lite'."
        )
    if model_name not in _SESSIONS:
        print(f"[roto_studio] Loading commercial-safe matting model (CPU): {model_name} ...")
        _SESSIONS[model_name] = new_session(model_name, providers=["CPUExecutionProvider"])
    return _SESSIONS[model_name]


def extract_alpha_mask(
    img_rgb: np.ndarray,
    model_name: str = "isnet-general-use",
    erode_px: int = 1,
    feather_px: float = 0.8,
    fill_holes: bool = True,
) -> np.ndarray:
    pil_in = Image.fromarray(img_rgb)
    session = get_session(model_name)
    out = remove(pil_in, session=session, only_mask=True, post_process_mask=True)
    mask = np.array(out)
    if mask.ndim == 3:
        mask = mask[:, :, 0]

    if fill_holes:
        k_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k_close)

    if erode_px > 0:
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (erode_px * 2 + 1, erode_px * 2 + 1))
        mask = cv2.erode(mask, kernel, iterations=1)

    if feather_px > 0:
        mask = cv2.GaussianBlur(mask, (0, 0), sigmaX=feather_px, sigmaY=feather_px)
        mask = np.clip((mask.astype(np.float32) - 10.0) * (255.0 / 235.0), 0, 255).astype(np.uint8)

    return mask


def generate_torn_paper_rgba(
    img_rgb: np.ndarray,
    alpha: np.ndarray,
    border_px: int = 16,
    paper_color: tuple[int, int, int] = (238, 229, 212),
    add_shadow: bool = True,
    seed: int = 42,
) -> np.ndarray:
    rng = np.random.default_rng(seed)
    pad = border_px + (40 if add_shadow else 10)

    rgb_p = np.pad(img_rgb, ((pad, pad), (pad, pad), (0, 0)), mode="edge")
    a_p = np.pad(alpha, ((pad, pad), (pad, pad)), mode="constant", constant_values=0)
    H, W = a_p.shape

    dist_out = cv2.distanceTransform(255 - (a_p > 128).astype(np.uint8) * 255, cv2.DIST_L2, 5)
    noise1 = cv2.resize(rng.normal(0, 1, (max(8, H // 32), max(8, W // 32))).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    noise2 = cv2.resize(rng.normal(0, 1, (max(16, H // 10), max(16, W // 10))).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    noise3 = cv2.resize(rng.normal(0, 1, (max(32, H // 4), max(32, W // 4))).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    deckle = border_px + noise1 * (border_px * 0.35) + noise2 * (border_px * 0.22) + noise3 * (border_px * 0.12)
    deckle = np.clip(deckle, border_px * 0.35, border_px * 1.65)

    paper_mask = (dist_out <= deckle).astype(np.float32)
    paper_mask = np.maximum(paper_mask, (a_p > 20).astype(np.float32))
    paper_mask = cv2.GaussianBlur(paper_mask, (3, 3), 0.7)

    grain = rng.normal(0, 7.0, (H, W, 1)).astype(np.float32)
    paper_rgb = np.zeros((H, W, 3), dtype=np.float32)
    paper_rgb[:, :, 0] = paper_color[0]
    paper_rgb[:, :, 1] = paper_color[1]
    paper_rgb[:, :, 2] = paper_color[2]
    edge_band = np.clip(1.0 - np.abs(dist_out - deckle) / 4.0, 0.0, 1.0)[:, :, None]
    paper_rgb = np.clip(paper_rgb + grain - edge_band * 18.0, 0, 255)

    subj_a = (a_p.astype(np.float32) / 255.0)[:, :, None]
    comp_rgb = rgb_p.astype(np.float32) * subj_a + paper_rgb * (1.0 - subj_a)
    comp_a = np.clip(paper_mask * 255.0, 0, 255).astype(np.uint8)

    if not add_shadow:
        return np.dstack([comp_rgb.astype(np.uint8), comp_a])

    sx, sy = 12, 16
    M = np.float32([[1, 0, sx], [0, 1, sy]])
    sh_mask = cv2.warpAffine(comp_a, M, (W, H), borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    sh_mask = cv2.GaussianBlur(sh_mask.astype(np.float32), (0, 0), sigmaX=12.0, sigmaY=12.0) / 255.0 * 0.58

    fg_a = comp_a.astype(np.float32) / 255.0
    out_a = fg_a + sh_mask * (1.0 - fg_a)
    safe_a = np.maximum(out_a, 1e-6)
    sh_rgb = np.array([18.0, 14.0, 10.0], dtype=np.float32)[None, None, :]
    out_rgb = (comp_rgb * fg_a[:, :, None] + sh_rgb * (sh_mask * (1.0 - fg_a))[:, :, None]) / safe_a[:, :, None]
    return np.dstack([np.clip(out_rgb, 0, 255).astype(np.uint8), np.clip(out_a * 255.0, 0, 255).astype(np.uint8)])


def cmd_cutout(args) -> None:
    inp = Path(args.input)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)

    img_bgr = cv2.imread(str(inp))
    if img_bgr is None:
        raise FileNotFoundError(f"Could not read {inp}")
    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    alpha = extract_alpha_mask(img_rgb, model_name=args.model, erode_px=args.erode, feather_px=args.feather)

    if args.mode == "clean":
        rgba = np.dstack([img_rgb, alpha])
        if args.crop:
            ys, xs = np.where(alpha > 10)
            if len(xs) > 0:
                pad = 8
                rgba = rgba[max(0, ys.min() - pad) : min(alpha.shape[0], ys.max() + pad), max(0, xs.min() - pad) : min(alpha.shape[1], xs.max() + pad)]
        Image.fromarray(rgba).save(out)
    elif args.mode == "torn-paper":
        rgba = generate_torn_paper_rgba(img_rgb, alpha, border_px=args.border, add_shadow=args.shadow)
        if args.crop:
            ys, xs = np.where(rgba[:, :, 3] > 8)
            if len(xs) > 0:
                pad = 8
                rgba = rgba[max(0, ys.min() - pad) : min(rgba.shape[0], ys.max() + pad), max(0, xs.min() - pad) : min(rgba.shape[1], xs.max() + pad)]
        Image.fromarray(rgba).save(out)
    elif args.mode == "selective-color":
        gray = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2GRAY)
        bg_bw = np.dstack([gray, gray, gray]).astype(np.float32) * 0.92
        a = (alpha.astype(np.float32) / 255.0)[:, :, None]
        comp = np.clip(img_rgb.astype(np.float32) * a + bg_bw * (1.0 - a), 0, 255).astype(np.uint8)
        Image.fromarray(comp).save(out)

    print(f"[roto_studio] Saved {args.mode} cutout ({args.model}) -> {out}")


def cmd_split25d(args) -> None:
    inp = Path(args.input)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    img_bgr = cv2.imread(str(inp))
    if img_bgr is None:
        raise FileNotFoundError(f"Could not read {inp}")
    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    alpha = extract_alpha_mask(img_rgb, model_name=args.model, erode_px=args.erode, feather_px=0.8)

    Image.fromarray(np.dstack([img_rgb, alpha])).save(out_dir / "hero_cutout.png")
    Image.fromarray(alpha).save(out_dir / "alpha_mask.png")
    Image.fromarray(generate_torn_paper_rgba(img_rgb, alpha, border_px=14, add_shadow=True)).save(out_dir / "hero_torn.png")

    dil_k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19))
    inpaint_mask = cv2.dilate((alpha > 30).astype(np.uint8) * 255, dil_k)
    bg_inpainted_bgr = cv2.inpaint(img_bgr, inpaint_mask, inpaintRadius=12, flags=cv2.INPAINT_TELEA)
    blur_bg = cv2.GaussianBlur(bg_inpainted_bgr, (9, 9), 2.5)
    soft_m = (cv2.GaussianBlur(inpaint_mask.astype(np.float32), (21, 21), 6.0) / 255.0)[:, :, None]
    bg_final_bgr = np.clip(blur_bg * soft_m + bg_inpainted_bgr * (1.0 - soft_m), 0, 255).astype(np.uint8)
    cv2.imwrite(str(out_dir / "bg_clean_inpainted.jpg"), bg_final_bgr, [cv2.IMWRITE_JPEG_QUALITY, 94])
    cv2.imwrite(str(out_dir / "bg_bw_inpainted.jpg"), cv2.cvtColor(bg_final_bgr, cv2.COLOR_BGR2GRAY), [cv2.IMWRITE_JPEG_QUALITY, 94])
    print(f"[roto_studio] 2.5D Parallax layers ready in {out_dir}")


def cmd_roto_video(args) -> None:
    inp = Path(args.input)
    out_dir = Path(args.out_dir)
    frames_in = out_dir / "frames_in"
    frames_rgba = out_dir / "frames_rgba"
    frames_demo = out_dir / "frames_demo"
    for d in (frames_in, frames_rgba, frames_demo):
        d.mkdir(parents=True, exist_ok=True)

    fps = args.fps
    vf_scale = f"fps={fps},scale={args.width}:-2:flags=lanczos"
    run_ffmpeg(["-y", "-ss", str(args.start), "-t", str(args.duration), "-i", str(inp), "-vf", vf_scale, str(frames_in / "f_%04d.png")])
    in_paths = sorted(frames_in.glob("f_*.png"))
    if not in_paths:
        raise RuntimeError("No frames extracted from video.")

    session = get_session(args.model)
    prev_gray = None
    prev_alpha = None

    for idx, fpath in enumerate(in_paths):
        img_bgr = cv2.imread(str(fpath))
        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
        H, W = gray.shape

        raw_mask = np.array(remove(Image.fromarray(img_rgb), session=session, only_mask=True, post_process_mask=True))
        if raw_mask.ndim == 3:
            raw_mask = raw_mask[:, :, 0]
        cur_alpha = raw_mask.astype(np.float32)

        if prev_gray is not None and prev_alpha is not None:
            flow = cv2.calcOpticalFlowFarneback(prev_gray, gray, None, 0.5, 3, 15, 3, 5, 1.2, 0)
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            warped_prev = cv2.remap(prev_alpha, xx - flow[:, :, 0], yy - flow[:, :, 1], interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            diff = np.abs(cur_alpha - warped_prev)
            weight_prev = np.where(diff < 75.0, 0.35, 0.08).astype(np.float32)
            cur_alpha = cur_alpha * (1.0 - weight_prev) + warped_prev * weight_prev

        prev_gray = gray
        prev_alpha = cur_alpha
        clean_a = cv2.GaussianBlur(cur_alpha, (3, 3), 0.7)
        clean_a = np.clip((clean_a - 8.0) * (255.0 / 239.0), 0, 255).astype(np.uint8)
        rgba = np.dstack([img_rgb, clean_a])
        Image.fromarray(rgba).save(frames_rgba / fpath.name)

        if args.demo_text:
            bg_canvas = Image.fromarray(img_rgb).convert("RGBA")
            txt_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw = ImageDraw.Draw(txt_layer)
            font = load_font("sans_bold", int(W * 0.18))
            t_progress = idx / max(1, len(in_paths) - 1)
            ease = 1.0 - (1.0 - t_progress) ** 3
            bbox = draw.textbbox((0, 0), args.demo_text, font=font)
            tx = int((W - (bbox[2] - bbox[0])) / 2)
            ty = int(H * 0.22 + (1.0 - ease) * 60)
            draw.text((tx, ty), args.demo_text, fill=(235, 224, 198, 245), font=font)
            Image.alpha_composite(Image.alpha_composite(bg_canvas, txt_layer), Image.fromarray(rgba)).convert("RGB").save(frames_demo / fpath.name)

    run_ffmpeg([
        "-y", "-framerate", str(fps), "-i", str(frames_rgba / "f_%04d.png"),
        "-c:v", "libvpx-vp9", "-g", "1", "-pix_fmt", "yuva420p", "-auto-alt-ref", "0", "-b:v", "2.5M",
        str(out_dir / "fg_alpha.webm"),
    ])
    run_ffmpeg([
        "-y", "-framerate", str(fps), "-i", str(frames_in / "f_%04d.png"),
        "-c:v", "libx264", "-g", "1", "-pix_fmt", "yuv420p", "-crf", "17",
        str(out_dir / "bg_source.mp4"),
    ])
    if args.demo_text:
        run_ffmpeg([
            "-y", "-framerate", str(fps), "-i", str(frames_demo / "f_%04d.png"),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
            str(out_dir / "demo_text_behind.mp4"),
        ])
    print(f"[roto_studio] Rotoscoping complete -> {out_dir}")


def main() -> int:
    p = argparse.ArgumentParser(description="Commercial-Safe Linux Cutout, 2.5D Split & Video Rotoscoping")
    sub = p.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("cutout")
    p1.add_argument("input")
    p1.add_argument("output")
    p1.add_argument("--mode", choices=["clean", "torn-paper", "selective-color"], default="clean")
    p1.add_argument("--model", default="isnet-general-use")
    p1.add_argument("--border", type=int, default=16)
    p1.add_argument("--erode", type=int, default=1)
    p1.add_argument("--feather", type=float, default=0.8)
    p1.add_argument("--shadow", action="store_true")
    p1.add_argument("--crop", action="store_true")
    p1.set_defaults(func=cmd_cutout)

    p2 = sub.add_parser("split25d")
    p2.add_argument("input")
    p2.add_argument("out_dir")
    p2.add_argument("--model", default="isnet-general-use")
    p2.add_argument("--erode", type=int, default=1)
    p2.set_defaults(func=cmd_split25d)

    p3 = sub.add_parser("roto-video")
    p3.add_argument("input")
    p3.add_argument("out_dir")
    p3.add_argument("--start", type=float, default=0.0)
    p3.add_argument("--duration", type=float, default=3.0)
    p3.add_argument("--fps", type=int, default=10)
    p3.add_argument("--width", type=int, default=720)
    p3.add_argument("--model", default="u2net_human_seg")
    p3.add_argument("--demo-text", default="")
    p3.set_defaults(func=cmd_roto_video)

    args = p.parse_args()
    args.func(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
