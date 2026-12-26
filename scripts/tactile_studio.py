#!/usr/bin/env python3
"""
TACTILE STUDIO (Linux Edition) — Procedural editorial prop & surface generator.
Adapted from 99phx/documentary-collage-motion (MIT License, Copyright (c) 2026 Paul Dantas).
Fixed for Linux OFL fonts with Portuguese diacritics and 1080x1920 vertical canvas support.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

sys.path.insert(0, str(Path(__file__).resolve().parent))
from font_utils import load_font


def make_paper_base(w: int, h: int, base_rgb: tuple[int, int, int], grain_amp: float = 8.5, warmth_grad: bool = True, seed: int = 42) -> Image.Image:
    rng = np.random.default_rng(seed)
    arr = np.zeros((h, w, 3), dtype=np.float32)
    arr[:, :] = base_rgb
    low = rng.normal(0, 1.0, (max(4, h // 24), max(4, w // 24))).astype(np.float32)
    low = cv2.resize(low, (w, h), interpolation=cv2.INTER_CUBIC)
    low = cv2.GaussianBlur(low, (0, 0), 18)
    for c in range(3):
        arr[:, :, c] += low * (grain_amp * 1.15)
    arr += rng.normal(0, grain_amp * 0.55, (h, w, 1)).astype(np.float32)
    if warmth_grad:
        yy, xx = np.mgrid[0:h, 0:w]
        dist = np.hypot((xx - w * 0.5) / (w * 0.65), (yy - h * 0.5) / (h * 0.65))
        vig = np.clip(1.0 - 0.16 * (dist ** 2), 0.78, 1.0)
        arr *= vig[:, :, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def cmd_polaroid(args) -> None:
    PW, PH = 520, 624
    card = make_paper_base(PW, PH, (240, 234, 220), grain_amp=5.0, warmth_grad=False, seed=args.seed).convert("RGBA")
    photo = Image.open(args.input).convert("RGB")
    pw, ph = photo.size
    win_w, win_h = 460, 444
    scale = max(win_w / pw, win_h / ph)
    photo = photo.resize((int(pw * scale), int(ph * scale)), Image.Resampling.LANCZOS)
    cx, cy = (photo.width - win_w) // 2, (photo.height - win_h) // 2
    photo = photo.crop((cx, cy, cx + win_w, cy + win_h))
    photo = ImageEnhance.Contrast(photo).enhance(1.18)
    photo = ImageEnhance.Color(photo).enhance(0.86)
    p_arr = np.array(photo, dtype=np.float32)
    tint = (1.02, 0.96, 0.88)
    for c in range(3):
        p_arr[:, :, c] = np.clip(p_arr[:, :, c] * tint[c], 0, 255)
    yy, xx = np.mgrid[0:win_h, 0:win_w]
    dist = np.hypot((xx - win_w * 0.5) / (win_w * 0.62), (yy - win_h * 0.5) / (win_h * 0.62))
    p_arr *= np.clip(1.0 - 0.24 * (dist ** 2.2), 0.65, 1.0)[:, :, None]
    photo_graded = Image.fromarray(p_arr.astype(np.uint8)).convert("RGBA")

    draw = ImageDraw.Draw(card)
    x_in, y_in = 30, 32
    draw.rectangle((x_in - 2, y_in - 2, x_in + win_w + 2, y_in + win_h + 2), outline=(145, 136, 122, 255), width=2)
    card.paste(photo_graded, (x_in, y_in))
    draw.line((x_in, y_in, x_in + win_w, y_in), fill=(24, 20, 16, 160), width=3)
    draw.line((x_in, y_in, x_in, y_in + win_h), fill=(24, 20, 16, 130), width=2)
    draw.rectangle((0, 0, PW - 1, PH - 1), outline=(176, 166, 148, 255), width=2)

    draw.text((34, 496), args.tag, font=load_font("mono", 18), fill=(104, 92, 78, 255))
    draw.text((34, 526), args.caption, font=load_font("serif_italic", 32), fill=(28, 24, 20, 255))
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    card.save(args.output)
    print(f"[tactile_studio] Saved Polaroid -> {args.output}")


def cmd_broadsheet_swaps(args) -> None:
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    configs = [
        (1, (226, 218, 200), -5.5, args.masthead_1, "EDIÇÃO DE ARQUIVO", "broadsheet"),
        (2, (214, 206, 188), 4.8, args.masthead_2, "LIVRO DE REGISTROS", "ledger"),
        (3, (230, 224, 212), -3.2, args.masthead_3, "BOLETIM DIÁRIO", "broadsheet"),
        (4, (206, 198, 182), 6.2, args.masthead_4, "CADERNO OFICIAL", "ledger"),
    ]
    out_w, out_h = args.width, args.height
    for idx, bg_rgb, angle_deg, headline, subhead, style in configs:
        W, H = int(out_w * 1.28), int(out_h * 1.18)
        img = make_paper_base(W, H, bg_rgb, grain_amp=8.5, seed=100 + idx)
        d = ImageDraw.Draw(img)
        ink, ink_mid, ink_faint, red_ink = (36, 31, 26), (72, 64, 54), (118, 108, 94), (146, 38, 32)
        scale = W / 960.0
        f_mast = load_font("serif_bold", int(46 * scale))
        f_sub = load_font("mono", int(18 * scale))
        f_body = load_font("serif_italic" if style == "ledger" else "mono", int(15 * scale))

        m = int(60 * scale)
        d.line((m, int(86 * scale), W - m, int(86 * scale)), fill=ink, width=max(2, int(5 * scale)))
        d.line((m, int(96 * scale), W - m, int(96 * scale)), fill=ink, width=max(1, int(2 * scale)))
        d.text((W // 2, int(128 * scale)), headline, font=f_mast, fill=ink, anchor="mm")
        d.line((m, int(164 * scale), W - m, int(164 * scale)), fill=ink_mid, width=max(1, int(2 * scale)))
        d.text((m + 10, int(180 * scale)), subhead, font=f_sub, fill=ink_mid)
        d.text((W - m - 10, int(180 * scale)), f"NO. {1402 + idx * 117}", font=f_sub, fill=ink_mid, anchor="ra")
        d.line((m, int(208 * scale), W - m, int(208 * scale)), fill=ink, width=max(2, int(3 * scale)))

        if style == "broadsheet":
            cols = [int(70 * scale), int(355 * scale), int(640 * scale)]
            d.line((int(338 * scale), int(224 * scale), int(338 * scale), H - m), fill=ink_faint, width=1)
            d.line((int(622 * scale), int(224 * scale), int(622 * scale), H - m), fill=ink_faint, width=1)
            for ci, cx in enumerate(cols):
                y = int(236 * scale)
                d.text((cx, y), f"SEÇÃO 0{ci + 1}", font=f_sub, fill=red_ink if ci == 1 else ink)
                y += int(30 * scale)
                d.line((cx, y, cx + int(250 * scale), y), fill=ink_mid, width=1)
                y += int(18 * scale)
                for li in range(48):
                    if y > H - int(100 * scale):
                        break
                    d.text((cx, y), f"DOC {(li + 1):02d} · {args.topic.upper()[:16]}", font=f_body, fill=ink_mid if li % 3 else ink)
                    y += int(24 * scale)
        else:
            for rx in [int(60 * scale), int(280 * scale), int(490 * scale), int(690 * scale), W - m]:
                d.line((rx, int(212 * scale), rx, H - m), fill=red_ink if rx in (int(280 * scale), int(690 * scale)) else ink_faint, width=2)
            y, r_idx = int(240 * scale), 0
            while y < H - int(90 * scale):
                d.line((m, y, W - m, y), fill=(138, 152, 166) if r_idx % 4 else red_ink, width=1)
                val = 1000 + (r_idx * 175 + idx * 90) % 8500
                d.text((int(78 * scale), y - int(24 * scale)), f"ITEM {(r_idx % 24) + 1:02d} · {args.topic.upper()[:10]}", font=f_sub, fill=ink_mid)
                d.text((int(470 * scale), y - int(24 * scale)), f"{val:,.2f}", font=f_sub, fill=ink, anchor="ra")
                d.text((int(670 * scale), y - int(24 * scale)), f"{((r_idx * 7 + idx * 3) % 99) / 10.0:.1f}%", font=f_sub, fill=red_ink, anchor="ra")
                y += int(42 * scale)
                r_idx += 1

        rot = img.rotate(angle_deg, resample=Image.Resampling.BICUBIC, fillcolor=bg_rgb)
        left, top = (rot.width - out_w) // 2, (rot.height - out_h) // 2
        out = ImageEnhance.Contrast(rot.crop((left, top, left + out_w, top + out_h))).enhance(0.84)
        out.save(out_dir / f"tex_news_swap_{idx}.jpg", quality=92)
    print(f"[tactile_studio] Saved 4 alternating swap sheets ({out_w}x{out_h}) -> {out_dir}")


def cmd_gate1_sheet(args) -> None:
    files = [Path(p) for p in args.inputs]
    n = len(files)
    cols = min(5, max(1, args.cols))
    rows = (n + cols - 1) // cols
    cell_w, cell_h = 340, 420
    sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), (24, 24, 26))
    sdraw = ImageDraw.Draw(sheet)
    f_lbl = load_font("mono", 15)

    yy, xx = np.mgrid[0 : cell_h - 56, 0 : cell_w - 20]
    pat = ((xx // 18) + (yy // 18)) % 2
    chk = np.zeros((cell_h - 56, cell_w - 20, 3), dtype=np.uint8)
    chk[pat == 0] = (185, 185, 185)
    chk[pat == 1] = (132, 132, 132)
    chk_pil = Image.fromarray(chk).convert("RGBA")

    for i, fp in enumerate(files):
        r, c = divmod(i, cols)
        x, y = c * cell_w, r * cell_h
        bg = chk_pil.copy()
        im = Image.open(fp).convert("RGBA")
        im.thumbnail((cell_w - 36, cell_h - 72), Image.Resampling.LANCZOS)
        bg.alpha_composite(im, ((bg.width - im.width) // 2, (bg.height - im.height) // 2))
        sheet.paste(bg.convert("RGB"), (x + 10, y + 10))
        sdraw.text((x + 14, y + cell_h - 34), f"{i + 1}. {fp.name}"[:34], font=f_lbl, fill=(238, 236, 228))

    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.output)
    print(f"[tactile_studio] Saved Gate 1 checkerboard sheet ({n} items) -> {args.output}")


def main() -> int:
    p = argparse.ArgumentParser(description="Viral Shorts Studio Tactile Asset Generator (Linux OFL)")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp1 = sub.add_parser("polaroid")
    sp1.add_argument("input")
    sp1.add_argument("output")
    sp1.add_argument("--tag", default="DOC 01 · ARQUIVO")
    sp1.add_argument("--caption", default="estudo editorial")
    sp1.add_argument("--seed", type=int, default=42)
    sp1.set_defaults(func=cmd_polaroid)

    sp2 = sub.add_parser("broadsheet-swaps")
    sp2.add_argument("out_dir")
    sp2.add_argument("--topic", default="DOCUMENTÁRIO")
    sp2.add_argument("--width", type=int, default=1080)
    sp2.add_argument("--height", type=int, default=1920)
    sp2.add_argument("--masthead-1", default="GAZETA DO ARQUIVO")
    sp2.add_argument("--masthead-2", default="LIVRO DE CONTAS")
    sp2.add_argument("--masthead-3", default="CRÔNICA DIÁRIA")
    sp2.add_argument("--masthead-4", default="REGISTRO NACIONAL")
    sp2.set_defaults(func=cmd_broadsheet_swaps)

    sp3 = sub.add_parser("gate1-sheet")
    sp3.add_argument("output")
    sp3.add_argument("inputs", nargs="+")
    sp3.add_argument("--cols", type=int, default=5)
    sp3.set_defaults(func=cmd_gate1_sheet)

    args = p.parse_args()
    args.func(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
