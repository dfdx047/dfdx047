#!/usr/bin/env python3
"""Wrap Platane/snk SVG output in a vibrant Synthwave frame without altering keyframes."""

from __future__ import annotations

import re
import sys
from pathlib import Path


def style_snake_svg(svg_text: str) -> str:
    """Inject Synthwave frame, gradient border, header telemetry, and surface tokens."""
    vb_match = re.search(r'viewBox="([^"]+)"', svg_text)
    if not vb_match:
        raise ValueError("Missing viewBox attribute in snake SVG")

    parts = [float(p) for p in vb_match.group(1).split()]
    if len(parts) != 4:
        raise ValueError(f"Unexpected viewBox format: {vb_match.group(1)}")

    vx, vy, vw, vh = parts
    pad_x = 18.0
    pad_top = 34.0
    pad_bottom = 10.0

    nx = vx - pad_x
    ny = vy - pad_top
    nw = vw + 2.0 * pad_x
    nh = vh + pad_top + pad_bottom

    out_w = 1200
    out_h = round(out_w * nh / nw)

    svg_text = re.sub(
        r'viewBox="[^"]+"',
        f'viewBox="{nx:.1f} {ny:.1f} {nw:.1f} {nh:.1f}"',
        svg_text,
        count=1,
    )
    svg_text = re.sub(r'\bwidth="[^"]+"', f'width="{out_w}"', svg_text, count=1)
    svg_text = re.sub(r'\bheight="[^"]+"', f'height="{out_h}"', svg_text, count=1)

    svg_text = re.sub(r"--cb:[^;}\s]+", "--cb:#321E59", svg_text, count=1)
    svg_text = re.sub(r"--ce:[^;}\s]+", "--ce:#180E2E", svg_text, count=1)

    header_y = ny + 26.0
    left_x = nx + 24.0
    right_x = nx + nw - 24.0
    rule_y = ny + 36.0

    frame_markup = (
        '<defs>'
        '<linearGradient id="synthBg" x1="0%" y1="0%" x2="100%" y2="100%">'
        '<stop offset="0%" stop-color="#0A0618"/>'
        '<stop offset="100%" stop-color="#140928"/>'
        '</linearGradient>'
        '<linearGradient id="synthBorder" x1="0%" y1="0%" x2="100%" y2="100%">'
        '<stop offset="0%" stop-color="#00F0FF" stop-opacity="0.52"/>'
        '<stop offset="50%" stop-color="#9D4EDD" stop-opacity="0.42"/>'
        '<stop offset="100%" stop-color="#FF2A85" stop-opacity="0.52"/>'
        '</linearGradient>'
        '</defs>'
        f'<rect x="{nx:.1f}" y="{ny:.1f}" width="{nw:.1f}" height="{nh:.1f}" rx="10" fill="url(#synthBg)"/>'
        f'<rect x="{nx + 0.5:.1f}" y="{ny + 0.5:.1f}" width="{nw - 1.0:.1f}" height="{nh - 1.0:.1f}" rx="10" '
        f'fill="none" stroke="url(#synthBorder)" stroke-width="1"/>'
        f'<text x="{left_x:.1f}" y="{header_y:.1f}" fill="#00F0FF" '
        f'font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" '
        f'font-size="9" font-weight="700" letter-spacing="1.4">CONTRIBUTION TELEMETRY // 52-WEEK COMMIT MATRIX</text>'
        f'<text x="{right_x:.1f}" y="{header_y:.1f}" text-anchor="end" fill="#B8A9D9" '
        f'font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" '
        f'font-size="8.5" letter-spacing="1.2">PALETTE: #180E2E -&gt; #FF2A85 // SNAKE #00F0FF</text>'
        f'<line x1="{left_x:.1f}" y1="{rule_y:.1f}" x2="{right_x:.1f}" y2="{rule_y:.1f}" '
        f'stroke="#2F1B54" stroke-width="0.9"/>'
    )

    if "</style>" in svg_text:
        svg_text = svg_text.replace("</style>", "</style>" + frame_markup, 1)
    else:
        svg_text = re.sub(r"(<svg[^>]*>)", r"\1" + frame_markup, svg_text, count=1)

    return svg_text


def main() -> int:
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <path-to-snake.svg>", file=sys.stderr)
        return 1

    path = Path(sys.argv[1])
    raw = path.read_text(encoding="utf-8")
    styled = style_snake_svg(raw)
    path.write_text(styled, encoding="utf-8")
    print(f"Styled Synthwave frame in {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
