#!/usr/bin/env python3
"""Generate the Synthwave / Outrun animated geometric hero SVG for dfdx047."""

from __future__ import annotations

import argparse
import math
from pathlib import Path

WIDTH = 1200
HEIGHT = 340
CX = 945.0
CY = 162.0
HORIZON_Y = 246.0
FRAMES = 48
DURATION_SEC = 16


def rot_4d(
    v: tuple[float, float, float, float],
    a_xw: float,
    a_yz: float,
    a_xz: float,
    a_zw: float,
) -> tuple[float, float, float, float]:
    """Rotate a 4D point across XW, YZ, XZ, and ZW planes."""
    x, y, z, w = v

    c, s = math.cos(a_xw), math.sin(a_xw)
    x, w = x * c - w * s, x * s + w * c

    c, s = math.cos(a_yz), math.sin(a_yz)
    y, z = y * c - z * s, y * s + z * c

    c, s = math.cos(a_xz), math.sin(a_xz)
    x, z = x * c - z * s, x * s + z * c

    c, s = math.cos(a_zw), math.sin(a_zw)
    z, w = z * c - w * s, z * s + w * c

    return (x, y, z, w)


def project_4d_to_2d(
    v: tuple[float, float, float, float],
    scale: float = 36.0,
) -> tuple[float, float]:
    """Project a 4D point to 2D SVG coordinates via perspective projection."""
    x, y, z, w = v
    d4 = 3.2
    f4 = d4 / (d4 - w)
    x3, y3, z3 = x * f4, y * f4, z * f4

    d3 = 5.4
    f3 = d3 / (d3 - z3)
    return (CX + x3 * scale * f3, CY + y3 * scale * f3)


def rot_3d(
    v: tuple[float, float, float],
    ax: float,
    ay: float,
    az: float,
) -> tuple[float, float, float]:
    """Rotate a 3D point around X, Y, Z axes."""
    x, y, z = v

    c, s = math.cos(ax), math.sin(ax)
    y, z = y * c - z * s, y * s + z * c

    c, s = math.cos(ay), math.sin(ay)
    x, z = x * c + z * s, -x * s + z * c

    c, s = math.cos(az), math.sin(az)
    x, y = x * c - y * s, x * s + y * c

    return (x, y, z)


def project_3d_to_2d(
    v: tuple[float, float, float],
    scale: float = 75.0,
) -> tuple[float, float]:
    """Project a 3D point to 2D SVG coordinates."""
    x, y, z = v
    d3 = 4.8
    f3 = d3 / (d3 - z)
    return (CX + x * scale * f3, CY + y * scale * f3)


def build_tesseract() -> tuple[list[tuple[float, float, float, float]], list[tuple[int, int]], list[tuple[int, int]]]:
    """Return 16 tesseract vertices, 24 cell edges, and 8 W-axis strut edges."""
    verts: list[tuple[float, float, float, float]] = []
    for i in range(16):
        x = 1.0 if (i & 1) else -1.0
        y = 1.0 if (i & 2) else -1.0
        z = 1.0 if (i & 4) else -1.0
        w = 1.0 if (i & 8) else -1.0
        verts.append((x, y, z, w))

    cube_edges: list[tuple[int, int]] = []
    w_struts: list[tuple[int, int]] = []
    for i in range(16):
        for bit in (1, 2, 4, 8):
            j = i ^ bit
            if i < j:
                if bit == 8:
                    w_struts.append((i, j))
                else:
                    cube_edges.append((i, j))
    return verts, cube_edges, w_struts


def build_icosahedron() -> tuple[list[tuple[float, float, float]], list[tuple[int, int]]]:
    """Return normalized 12 icosahedron vertices and 30 edges."""
    phi = (1.0 + math.sqrt(5.0)) / 2.0
    raw = [
        (-1, phi, 0), (1, phi, 0), (-1, -phi, 0), (1, -phi, 0),
        (0, -1, phi), (0, 1, phi), (0, -1, -phi), (0, 1, -phi),
        (phi, 0, -1), (phi, 0, 1), (-phi, 0, -1), (-phi, 0, 1),
    ]
    verts: list[tuple[float, float, float]] = []
    for x, y, z in raw:
        n = math.sqrt(x * x + y * y + z * z)
        verts.append((x / n, y / n, z / n))

    edges: list[tuple[int, int]] = []
    for i in range(len(verts)):
        for j in range(i + 1, len(verts)):
            dx = verts[i][0] - verts[j][0]
            dy = verts[i][1] - verts[j][1]
            dz = verts[i][2] - verts[j][2]
            if math.sqrt(dx * dx + dy * dy + dz * dz) < 1.15:
                edges.append((i, j))
    return verts, edges


def path_from_edges(pts: list[tuple[float, float]], edges: list[tuple[int, int]]) -> str:
    """Build compact SVG path string from 2D points and fixed edge pairs."""
    return "".join(f"M{pts[i][0]:.1f} {pts[i][1]:.1f}L{pts[j][0]:.1f} {pts[j][1]:.1f}" for i, j in edges)


def build_starfield() -> str:
    """Render deterministic starfield dots in upper cosmic sky."""
    stars = [
        (78, 56, 1.1, "#F8F4FF", 0.55), (142, 34, 0.9, "#00F0FF", 0.65),
        (218, 72, 1.2, "#F8F4FF", 0.45), (304, 28, 1.0, "#FF2A85", 0.55),
        (388, 62, 0.8, "#F8F4FF", 0.40), (462, 40, 1.3, "#00F0FF", 0.70),
        (534, 78, 0.9, "#C77DFF", 0.50), (618, 48, 1.1, "#F8F4FF", 0.55),
        (694, 86, 1.0, "#00F0FF", 0.55), (748, 42, 1.2, "#FF2A85", 0.60),
        (802, 74, 0.9, "#F8F4FF", 0.45), (1094, 62, 1.1, "#00F0FF", 0.65),
        (1148, 92, 0.9, "#FF2A85", 0.50), (1126, 44, 1.2, "#F8F4FF", 0.55),
        (652, 132, 0.8, "#C77DFF", 0.42), (766, 128, 1.0, "#00F0FF", 0.48),
        (1164, 152, 1.0, "#F8F4FF", 0.40), (586, 110, 0.9, "#FF2A85", 0.40),
    ]
    return "\n    ".join(
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" opacity="{op}"/>'
        for x, y, r, c, op in stars
    )


def build_outrun_sun_mask() -> str:
    """Create retro horizontal slit cutouts for the lower half of the Outrun sun."""
    # Sun center CY=162, R=98 -> y from 64 to 260 (clipped at HORIZON_Y=246)
    slits = [
        (166, 3.0),
        (179, 4.2),
        (193, 5.5),
        (208, 7.0),
        (225, 8.8),
        (243, 12.0),
    ]
    cutouts = [
        f'<rect x="{CX - 110:.1f}" y="{y}" width="220" height="{h}" fill="#000000"/>'
        for y, h in slits
    ]
    return (
        f'<mask id="sunCutMask">'
        f'<rect x="0" y="0" width="{WIDTH}" height="{HORIZON_Y:.0f}" fill="#FFFFFF"/>'
        + "".join(cutouts)
        + "</mask>"
    )


def build_perspective_grid(animated: bool, static_t: float | None) -> str:
    """Render 3D Synthwave perspective floor grid below HORIZON_Y."""
    vp_x = CX
    vp_y = 204.0
    floor_h = HEIGHT - HORIZON_Y
    lines = []

    # Perspective rays fanning out from vanishing point across full bottom width
    offsets = [-1750, -1380, -1060, -790, -560, -380, -235, -120, -40, 40, 120, 235, 380, 560, 790, 1060]
    for dx in offsets:
        bx = vp_x + dx
        # Compute intersection with HORIZON_Y
        t_h = (HORIZON_Y - vp_y) / (HEIGHT - vp_y)
        hx = vp_x + (bx - vp_x) * t_h
        lines.append(
            f'<line x1="{hx:.1f}" y1="{HORIZON_Y:.1f}" x2="{bx:.1f}" y2="{HEIGHT}" '
            f'stroke="#FF2A85" stroke-opacity="0.34" stroke-width="1"/>'
        )

    # Scrolling horizontal depth lines (seamless periodic spacing in perspective u in [0, 1))
    num_bands = 8
    grid_frames = 24
    dur_grid = 6
    if animated:
        h_lines = []
        for k in range(num_bands):
            ys = []
            ops = []
            for f in range(grid_frames + 1):
                u = ((k + (f / grid_frames)) % num_bands) / num_bands
                depth = u ** 2.15
                y = HORIZON_Y + depth * floor_h
                op = 0.14 + 0.42 * depth
                ys.append(f"{y:.1f}")
                ops.append(f"{op:.2f}")
            y_vals = ";".join(ys)
            op_vals = ";".join(ops)
            h_lines.append(
                f'<line x1="0" y1="{ys[0]}" x2="{WIDTH}" y2="{ys[0]}" stroke="#FF2A85" stroke-opacity="{ops[0]}" stroke-width="1">'
                f'<animate attributeName="y1" values="{y_vals}" dur="{dur_grid}s" repeatCount="indefinite"/>'
                f'<animate attributeName="y2" values="{y_vals}" dur="{dur_grid}s" repeatCount="indefinite"/>'
                f'<animate attributeName="stroke-opacity" values="{op_vals}" dur="{dur_grid}s" repeatCount="indefinite"/>'
                f'</line>'
            )
    else:
        t0 = static_t or 0.0
        h_lines = []
        for k in range(num_bands):
            u = ((k + t0) % num_bands) / num_bands
            depth = u ** 2.15
            y = HORIZON_Y + depth * floor_h
            op = 0.14 + 0.42 * depth
            h_lines.append(
                f'<line x1="0" y1="{y:.1f}" x2="{WIDTH}" y2="{y:.1f}" stroke="#FF2A85" stroke-opacity="{op:.2f}" stroke-width="1"/>'
            )

    return "\n      ".join(lines + h_lines)


def build_degree_ticks() -> str:
    """Create radial engineering degree ticks around centerpiece."""
    ticks = []
    r_inner = 92.0
    for deg in range(0, 360, 10):
        rad = math.radians(deg)
        major = deg % 30 == 0
        r_outer = 100.5 if major else 96.0
        stroke = "#00F0FF" if major else "#9D4EDD"
        op = "0.78" if major else "0.42"
        sw = "1.3" if major else "0.8"
        x1 = CX + math.cos(rad) * r_inner
        y1 = CY + math.sin(rad) * r_inner
        x2 = CX + math.cos(rad) * r_outer
        y2 = CY + math.sin(rad) * r_outer
        ticks.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{stroke}" stroke-opacity="{op}" stroke-width="{sw}"/>'
        )
    return "\n      ".join(ticks)


def build_tech_pills() -> str:
    """Render minimal neon-accented tech stack pills on the left block."""
    tags = [
        ("C / C++", "#00F0FF"),
        ("KOTLIN", "#FF2A85"),
        ("ARM64", "#C77DFF"),
        ("VULKAN", "#00F0FF"),
        ("ANDROID NDK", "#FF2A85"),
    ]
    x = 68.0
    y = 232
    h = 25
    parts = []
    for tag, accent in tags:
        w = len(tag) * 6.8 + 28
        parts.append(
            f'<g transform="translate({x:.1f},{y})">'
            f'<rect width="{w:.1f}" height="{h}" rx="4" fill="#140B29" fill-opacity="0.92" stroke="#3D236B" stroke-width="1"/>'
            f'<rect x="10" y="10.5" width="4" height="4" fill="{accent}"/>'
            f'<text x="20" y="16" fill="#F8F4FF" font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" '
            f'font-size="10" font-weight="700" letter-spacing="0.9">{tag}</text>'
            f'</g>'
        )
        x += w + 8
    return "\n  ".join(parts)


def generate_svg(static_t: float | None = None) -> str:
    """Generate either the full animated SVG or a deterministic static frame at t in [0, 1)."""
    t_verts, cube_edges, w_struts = build_tesseract()
    ico_verts, ico_edges = build_icosahedron()

    sample_ts = [static_t] if static_t is not None else [i / FRAMES for i in range(FRAMES + 1)]

    cube_paths: list[str] = []
    strut_paths: list[str] = []
    ico_paths: list[str] = []
    node_xs: list[list[str]] = [[] for _ in range(len(t_verts))]
    node_ys: list[list[str]] = [[] for _ in range(len(t_verts))]

    for t in sample_ts:
        phase = 2.0 * math.pi * t
        pts_4d = [
            project_4d_to_2d(rot_4d(v, 0.42 + phase, 0.28 + phase, 0.52, 0.18 + phase), scale=35.0)
            for v in t_verts
        ]
        cube_paths.append(path_from_edges(pts_4d, cube_edges))
        strut_paths.append(path_from_edges(pts_4d, w_struts))
        for idx, (px, py) in enumerate(pts_4d):
            node_xs[idx].append(f"{px:.1f}")
            node_ys[idx].append(f"{py:.1f}")

        pts_3d = [project_3d_to_2d(rot_3d(v, 0.38 - phase, 0.25 - phase, 0.20), scale=73.0) for v in ico_verts]
        ico_paths.append(path_from_edges(pts_3d, ico_edges))

    animated = static_t is None
    rot_outer = ""
    rot_mid = ""
    rot_ticks = ""
    if animated:
        rot_outer = f'<animateTransform attributeName="transform" type="rotate" from="0 {CX} {CY}" to="360 {CX} {CY}" dur="48s" repeatCount="indefinite"/>'
        rot_mid = f'<animateTransform attributeName="transform" type="rotate" from="360 {CX} {CY}" to="0 {CX} {CY}" dur="30s" repeatCount="indefinite"/>'
        rot_ticks = f'<animateTransform attributeName="transform" type="rotate" from="0 {CX} {CY}" to="360 {CX} {CY}" dur="64s" repeatCount="indefinite"/>'

    def anim_path(values: list[str]) -> str:
        if not animated:
            return ""
        return f'<animate attributeName="d" values="{";".join(values)}" dur="{DURATION_SEC}s" repeatCount="indefinite"/>'

    node_elements = []
    for idx in range(len(t_verts)):
        cx0 = node_xs[idx][0]
        cy0 = node_ys[idx][0]
        is_primary = idx in (0, 5, 10, 15)
        r = "2.7" if is_primary else "1.9"
        fill = "#FFFFFF" if is_primary else "#00F0FF"
        op = "0.98" if is_primary else "0.85"
        if animated:
            anim_xy = (
                f'<animate attributeName="cx" values="{";".join(node_xs[idx])}" dur="{DURATION_SEC}s" repeatCount="indefinite"/>'
                f'<animate attributeName="cy" values="{";".join(node_ys[idx])}" dur="{DURATION_SEC}s" repeatCount="indefinite"/>'
            )
        else:
            anim_xy = ""
        node_elements.append(
            f'<circle cx="{cx0}" cy="{cy0}" r="{r}" fill="{fill}" fill-opacity="{op}">{anim_xy}</circle>'
        )

    pulse_dot_anim = (
        '<animate attributeName="opacity" values="1;0.30;1" dur="2.2s" repeatCount="indefinite"/>'
        if animated
        else ""
    )
    ring_pulse_anim = (
        '<animate attributeName="r" values="4;10;4" dur="2.2s" repeatCount="indefinite"/>'
        '<animate attributeName="opacity" values="0.65;0;0.65" dur="2.2s" repeatCount="indefinite"/>'
        if animated
        else ""
    )

    static_rot_outer = f' transform="rotate({(static_t or 0.0) * 90:.1f} {CX} {CY})"' if not animated else ""
    static_rot_mid = f' transform="rotate({-(static_t or 0.0) * 135:.1f} {CX} {CY})"' if not animated else ""
    static_rot_ticks = f' transform="rotate({(static_t or 0.0) * 60:.1f} {CX} {CY})"' if not animated else ""

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" aria-label="DFD // DFDX047 — Synthwave Native ARM64 Ports, Static Recompilation, Hardware Telemetry">
  <defs>
    <clipPath id="heroClip">
      <rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" rx="12"/>
    </clipPath>
    <clipPath id="floorClip">
      <rect x="0" y="{HORIZON_Y:.0f}" width="{WIDTH}" height="{HEIGHT - HORIZON_Y:.0f}"/>
    </clipPath>
    <linearGradient id="skyGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#070412"/>
      <stop offset="52%" stop-color="#130829"/>
      <stop offset="100%" stop-color="#270D45"/>
    </linearGradient>
    <linearGradient id="floorGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#1B0833"/>
      <stop offset="100%" stop-color="#080412"/>
    </linearGradient>
    <linearGradient id="sunGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#FFE156"/>
      <stop offset="38%" stop-color="#FF7B00"/>
      <stop offset="74%" stop-color="#FF2A85"/>
      <stop offset="100%" stop-color="#9D4EDD"/>
    </linearGradient>
    <radialGradient id="sunAura" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#FF2A85" stop-opacity="0.34"/>
      <stop offset="55%" stop-color="#9D4EDD" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#090616" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="horizonLaser" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#00F0FF" stop-opacity="0.35"/>
      <stop offset="55%" stop-color="#FF2A85" stop-opacity="0.95"/>
      <stop offset="82%" stop-color="#FFE156" stop-opacity="0.90"/>
      <stop offset="100%" stop-color="#00F0FF" stop-opacity="0.55"/>
    </linearGradient>
    <linearGradient id="leftScrim" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#080414" stop-opacity="0.90"/>
      <stop offset="58%" stop-color="#0E0620" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="#0E0620" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="neonRule" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#00F0FF"/>
      <stop offset="50%" stop-color="#FF2A85"/>
      <stop offset="100%" stop-color="#9D4EDD" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="outerBorder" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#00F0FF" stop-opacity="0.55"/>
      <stop offset="50%" stop-color="#9D4EDD" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#FF2A85" stop-opacity="0.55"/>
    </linearGradient>
    <filter id="cyanGlow" x="-25%" y="-25%" width="150%" height="150%">
      <feGaussianBlur stdDeviation="2.4" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <filter id="magentaGlow" x="-25%" y="-25%" width="150%" height="150%">
      <feGaussianBlur stdDeviation="2.6" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    {build_outrun_sun_mask()}
  </defs>

  <g clip-path="url(#heroClip)">
    <!-- Cosmic Sky & Starfield -->
    <rect x="0" y="0" width="{WIDTH}" height="{HORIZON_Y:.0f}" fill="url(#skyGrad)"/>
    {build_starfield()}

    <!-- Subtle Vertical Sky Tech Grid -->
    <g opacity="0.10">
      <line x1="160" y1="0" x2="160" y2="{HORIZON_Y:.0f}" stroke="#9D4EDD" stroke-width="0.75"/>
      <line x1="320" y1="0" x2="320" y2="{HORIZON_Y:.0f}" stroke="#9D4EDD" stroke-width="0.75"/>
      <line x1="480" y1="0" x2="480" y2="{HORIZON_Y:.0f}" stroke="#9D4EDD" stroke-width="0.75"/>
      <line x1="640" y1="0" x2="640" y2="{HORIZON_Y:.0f}" stroke="#9D4EDD" stroke-width="0.75"/>
      <line x1="800" y1="0" x2="800" y2="{HORIZON_Y:.0f}" stroke="#9D4EDD" stroke-width="0.75"/>
      <line x1="0" y1="80" x2="{WIDTH}" y2="80" stroke="#9D4EDD" stroke-width="0.75"/>
      <line x1="0" y1="160" x2="{WIDTH}" y2="160" stroke="#9D4EDD" stroke-width="0.75"/>
    </g>

    <!-- Outrun Sun Aura & Striped Retro Sun -->
    <circle cx="{CX}" cy="{CY}" r="176" fill="url(#sunAura)"/>
    <circle cx="{CX}" cy="{CY}" r="96" fill="url(#sunGrad)" opacity="0.88" mask="url(#sunCutMask)"/>

    <!-- Synthwave Perspective Floor Grid -->
    <rect x="0" y="{HORIZON_Y:.0f}" width="{WIDTH}" height="{HEIGHT - HORIZON_Y:.0f}" fill="url(#floorGrad)"/>
    <g clip-path="url(#floorClip)">
      {build_perspective_grid(animated, static_t)}
    </g>

    <!-- Horizon Laser Divider -->
    <line x1="0" y1="{HORIZON_Y:.0f}" x2="{WIDTH}" y2="{HORIZON_Y:.0f}" stroke="url(#horizonLaser)" stroke-width="2" filter="url(#magentaGlow)"/>

    <!-- Left Readability Scrim -->
    <rect x="0" y="0" width="740" height="{HEIGHT}" fill="url(#leftScrim)"/>

    <!-- Crosshair Axes -->
    <line x1="{CX - 148:.1f}" y1="{CY}" x2="{CX + 148:.1f}" y2="{CY}" stroke="#00F0FF" stroke-opacity="0.25" stroke-width="0.8" stroke-dasharray="3 5"/>
    <line x1="{CX}" y1="{CY - 114:.1f}" x2="{CX}" y2="{CY + 114:.1f}" stroke="#00F0FF" stroke-opacity="0.25" stroke-width="0.8" stroke-dasharray="3 5"/>
    <text x="{CX + 132:.1f}" y="{CY - 6:.1f}" fill="#00F0FF" font-family="DejaVu Sans Mono, Menlo, Consolas, monospace" font-size="8.5" opacity="0.80">+X</text>
    <text x="{CX + 7:.1f}" y="{CY - 106:.1f}" fill="#00F0FF" font-family="DejaVu Sans Mono, Menlo, Consolas, monospace" font-size="8.5" opacity="0.80">+Y</text>

    <!-- Concentric Neon HUD Rings -->
    <g{static_rot_outer}>
      <circle cx="{CX}" cy="{CY}" r="118" fill="none" stroke="#9D4EDD" stroke-opacity="0.48" stroke-width="1" stroke-dasharray="6 6"/>
      <circle cx="{CX}" cy="{CY}" r="112" fill="none" stroke="#2E1B54" stroke-width="0.8"/>
      {rot_outer}
    </g>

    <g{static_rot_mid}>
      <circle cx="{CX}" cy="{CY}" r="105" fill="none" stroke="#00F0FF" stroke-opacity="0.68" stroke-width="1.4" stroke-dasharray="48 22 14 22"/>
      {rot_mid}
    </g>

    <g{static_rot_ticks}>
      {build_degree_ticks()}
      {rot_ticks}
    </g>

    <!-- Geodesic Icosahedron Wireframe -->
    <path d="{ico_paths[0]}" fill="none" stroke="#C77DFF" stroke-opacity="0.34" stroke-width="0.95" stroke-linejoin="round">
      {anim_path(ico_paths)}
    </path>

    <!-- 4D Tesseract W-Struts (Hot Magenta) -->
    <path d="{strut_paths[0]}" fill="none" stroke="#FF2A85" stroke-opacity="0.86" stroke-width="1.25" stroke-linecap="round" filter="url(#magentaGlow)">
      {anim_path(strut_paths)}
    </path>

    <!-- 4D Tesseract Primary Cell Wireframe (Electric Cyan) -->
    <path d="{cube_paths[0]}" fill="none" stroke="#00F0FF" stroke-opacity="0.96" stroke-width="1.5" stroke-linecap="round" filter="url(#cyanGlow)">
      {anim_path(cube_paths)}
    </path>

    <!-- Tesseract Vertex Nodes -->
    {''.join(node_elements)}

    <!-- Corner Registration Brackets -->
    <path d="M18 32 L18 18 L32 18" fill="none" stroke="#00F0FF" stroke-opacity="0.72" stroke-width="1.3"/>
    <path d="M1168 18 L1182 18 L1182 32" fill="none" stroke="#FF2A85" stroke-opacity="0.72" stroke-width="1.3"/>
    <path d="M18 308 L18 322 L32 322" fill="none" stroke="#FF2A85" stroke-opacity="0.72" stroke-width="1.3"/>
    <path d="M1168 322 L1182 322 L1182 308" fill="none" stroke="#00F0FF" stroke-opacity="0.72" stroke-width="1.3"/>

    <!-- Top Telemetry Bar -->
    <text x="68" y="38" fill="#8C7BB5" font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" letter-spacing="1.8">SYS // ARCH-ARM64 · REV 2026</text>

    <g transform="translate(866, 34)">
      <circle cx="0" cy="0" r="6" fill="none" stroke="#00F0FF" stroke-width="1.1" opacity="0.45">
        {ring_pulse_anim}
      </circle>
      <circle cx="0" cy="0" r="2.8" fill="#00F0FF">
        {pulse_dot_anim}
      </circle>
      <text x="12" y="3.5" fill="#B8A9D9" font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" letter-spacing="1.6">VULKAN 1.3 · STATIC RECOMP · 60HZ</text>
    </g>

    <!-- Left Editorial Synthwave Typography -->
    <line x1="68" y1="94" x2="98" y2="94" stroke="#00F0FF" stroke-width="2"/>
    <text x="110" y="98" fill="#00F0FF" font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" font-weight="700" letter-spacing="2.8">SYSTEMS &amp; ANDROID ENGINEERING</text>

    <text x="68" y="152" font-family="DejaVu Sans, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif" font-size="48" font-weight="800" letter-spacing="2.0">
      <tspan fill="#FFFFFF">DFD</tspan><tspan dx="10" fill="#FF2A85" filter="url(#magentaGlow)">//</tspan><tspan dx="10" fill="#00F0FF" filter="url(#cyanGlow)">DFDX047</tspan>
    </text>

    <rect x="68" y="170" width="540" height="2" fill="url(#neonRule)"/>

    <text x="68" y="201" fill="#E3D9FF" font-family="DejaVu Sans, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif" font-size="12" font-weight="600" letter-spacing="1.65">NATIVE ARM64 PORTS  ·  STATIC RECOMPILATION  ·  HARDWARE TELEMETRY</text>

    <!-- Tech Stack Pills -->
    {build_tech_pills()}

    <!-- Bottom Telemetry Bar -->
    <text x="68" y="310" fill="#9D8EC4" font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" letter-spacing="1.5">38.7223 N · 9.1393 W // PORTUGAL</text>
    <text x="1132" y="310" text-anchor="end" fill="#9D8EC4" font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" letter-spacing="1.5">4D TESSERACT PROJECTION · R4 -&gt; R3 -&gt; R2</text>
  </g>

  <!-- Crisp Neon Outer Hairline Border -->
  <rect x="0.6" y="0.6" width="{WIDTH - 1.2}" height="{HEIGHT - 1.2}" rx="12" fill="none" stroke="url(#outerBorder)" stroke-width="1.2"/>
</svg>
'''
    return svg


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Synthwave animated geometric hero SVG.")
    parser.add_argument(
        "--output",
        default="assets/hero-geometry.svg",
        help="Output SVG path (default: assets/hero-geometry.svg)",
    )
    parser.add_argument(
        "--export-frames",
        default=None,
        help="Optional directory to export 4 static keyframe SVGs for visual QA.",
    )
    args = parser.parse_args()

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    svg_text = generate_svg(static_t=None)
    out_path.write_text(svg_text, encoding="utf-8")
    print(f"Generated {out_path} ({len(svg_text.encode('utf-8')):,} bytes)")

    if args.export_frames:
        frames_dir = Path(args.export_frames)
        frames_dir.mkdir(parents=True, exist_ok=True)
        for idx, t in enumerate((0.0, 0.25, 0.50, 0.75)):
            frame_path = frames_dir / f"hero-frame-{idx}.svg"
            frame_path.write_text(generate_svg(static_t=t), encoding="utf-8")
            print(f"Exported QA frame {frame_path} (t={t:.2f})")


if __name__ == "__main__":
    main()
