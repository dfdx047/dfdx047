#!/usr/bin/env python3
"""Wrap Platane/snk SVG output in an F1 Editorial dark-gold frame without altering keyframes."""

from __future__ import annotations

import re
import sys
from pathlib import Path


def style_snake_svg(svg_text: str) -> str:
    """Inject F1 Editorial frame, header telemetry, and surface color tokens."""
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

    # Update root svg dimensions and viewBox
    svg_text = re.sub(
        r'viewBox="[^"]+"',
        f'viewBox="{nx:.1f} {ny:.1f} {nw:.1f} {nh:.1f}"',
        svg_text,
        count=1,
    )
    svg_text = re.sub(r'\bwidth="[^"]+"', f'width="{out_w}"', svg_text, count=1)
    svg_text = re.sub(r'\bheight="[^"]+"', f'height="{out_h}"', svg_text, count=1)

    # Harmonize empty cell and subtle cell border tokens
    svg_text = re.sub(r"--cb:[^;}\s]+", "--cb:#2A251F", svg_text, count=1)
    svg_text = re.sub(r"--ce:[^;}\s]+", "--ce:#1B1916", svg_text, count=1)

    header_y = ny + 26.0
    left_x = nx + 24.0
    right_x = nx + nw - 24.0
    rule_y = ny + 36.0

    frame_markup = (
        f'<rect x="{nx:.1f}" y="{ny:.1f}" width="{nw:.1f}" height="{nh:.1f}" rx="10" fill="#121110"/>'
        f'<rect x="{nx + 0.5:.1f}" y="{ny + 0.5:.1f}" width="{nw - 1.0:.1f}" height="{nh - 1.0:.1f}" rx="10" '
        f'fill="none" stroke="#E2B874" stroke-opacity="0.22" stroke-width="1"/>'
        f'<text x="{left_x:.1f}" y="{header_y:.1f}" fill="#E2B874" '
        f'font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" '
        f'font-size="9" font-weight="700" letter-spacing="1.4">CONTRIBUTION TELEMETRY // 52-WEEK COMMIT MATRIX</text>'
        f'<text x="{right_x:.1f}" y="{header_y:.1f}" text-anchor="end" fill="#8A8275" '
        f'font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" '
        f'font-size="8.5" letter-spacing="1.2">GRID: #1B1916 -&gt; #E2B874</text>'
        f'<line x1="{left_x:.1f}" y1="{rule_y:.1f}" x2="{right_x:.1f}" y2="{rule_y:.1f}" '
        f'stroke="#2A251F" stroke-width="0.8"/>'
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
    print(f"Styled F1 Editorial frame in {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
