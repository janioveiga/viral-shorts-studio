#!/usr/bin/env python3
"""
Linux-safe OFL font resolver with full Portuguese diacritic support (ã, õ, ç, á, é, í, ó, ú, â, ê, ô).
Searches plugin assets/fonts/ first, then standard Linux /usr/share/fonts paths,
falling back gracefully without relying on macOS /System/Library/Fonts.
"""

from __future__ import annotations

import os
from pathlib import Path
from PIL import ImageFont

PLUGIN_FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"

FONT_FAMILIES = {
    "sans_bold": [
        str(PLUGIN_FONTS / "InterDisplay-Bold.otf"),
        str(PLUGIN_FONTS / "Inter-Bold.ttf"),
        "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf",
        "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    ],
    "sans": [
        str(PLUGIN_FONTS / "Inter-Regular.ttf"),
        "/usr/share/fonts/opentype/inter/Inter-Regular.otf",
        "/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ],
    "serif_bold": [
        str(PLUGIN_FONTS / "Lora-Bold.ttf"),
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf",
    ],
    "serif_italic": [
        str(PLUGIN_FONTS / "Lora-Italic.ttf"),
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
    ],
    "mono": [
        str(PLUGIN_FONTS / "JetBrainsMono-Bold.ttf"),
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansMono-Regular.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
    ],
}


def resolve_font_path(family: str = "sans_bold") -> str | None:
    candidates = FONT_FAMILIES.get(family, FONT_FAMILIES["sans_bold"])
    for path in candidates:
        if os.path.exists(path):
            return path
    # Cross-family fallback so we never silently render tiny bitmap fonts
    for group in FONT_FAMILIES.values():
        for path in group:
            if os.path.exists(path):
                return path
    return None


def load_font(family: str = "sans_bold", size: int = 32) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    path = resolve_font_path(family)
    if path:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            pass
    return ImageFont.load_default()
