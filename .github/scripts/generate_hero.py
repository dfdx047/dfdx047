#!/usr/bin/env python3
"""Generate the F1 Editorial animated geometric hero SVG for dfdx047."""

from __future__ import annotations

import argparse
import math
import os
from pathlib import Path

WIDTH = 1200
HEIGHT = 340
CX = 945.0
CY = 172.0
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

    # XW plane
    c, s = math.cos(a_xw), math.sin(a_xw)
    x, w = x * c - w * s, x * s + w * c

    # YZ plane
    c, s = math.cos(a_yz), math.sin(a_yz)
    y, z = y * c - z * s, y * s + z * c

    # XZ plane (fixed tilt / slow drift)
    c, s = math.cos(a_xz), math.sin(a_xz)
    x, z = x * c - z * s, x * s + z * c

    # ZW plane
    c, s = math.cos(a_zw), math.sin(a_zw)
    z, w = z * c - w * s, z * s + w * c

    return (x, y, z, w)


def project_4d_to_2d(
    v: tuple[float, float, float, float],
    scale: float = 42.0,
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
    scale: float = 86.0,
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
            dist = math.sqrt(dx * dx + dy * dy + dz * dz)
            if dist < 1.15:
                edges.append((i, j))
    return verts, edges


def path_from_edges(pts: list[tuple[float, float]], edges: list[tuple[int, int]]) -> str:
    """Build compact SVG path string from 2D points and fixed edge pairs."""
    cmds = []
    for i, j in edges:
        x1, y1 = pts[i]
        x2, y2 = pts[j]
        cmds.append(f"M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}")
    return "".join(cmds)


def build_blueprint_grid() -> str:
    """Create crisp architectural blueprint grid and isometric drafting lines."""
    lines = []

    # Orthogonal drafting lines
    for x in range(40, WIDTH, 40):
        op = "0.08" if x % 160 == 0 else "0.035"
        lines.append(f'<line x1="{x}" y1="0" x2="{x}" y2="{HEIGHT}" stroke="#8A8275" stroke-opacity="{op}" stroke-width="0.75"/>')
    for y in range(40, HEIGHT, 40):
        op = "0.08" if y % 160 == 0 else "0.035"
        lines.append(f'<line x1="0" y1="{y}" x2="{WIDTH}" y2="{y}" stroke="#8A8275" stroke-opacity="{op}" stroke-width="0.75"/>')

    # Isometric construction lines centered on the centerpiece
    for deg in (30, 150, -30, -150):
        rad = math.radians(deg)
        dx = math.cos(rad) * 320
        dy = math.sin(rad) * 320
        lines.append(
            f'<line x1="{CX - dx:.1f}" y1="{CY - dy:.1f}" x2="{CX + dx:.1f}" y2="{CY + dy:.1f}" '
            f'stroke="#E2B874" stroke-opacity="0.065" stroke-width="0.75" stroke-dasharray="4 8"/>'
        )

    # Diagonal golden ratio guide line
    lines.append(
        f'<line x1="650" y1="340" x2="1080" y2="0" stroke="#E2B874" stroke-opacity="0.08" stroke-width="0.8"/>'
    )
    return "\n    ".join(lines)


def build_degree_ticks() -> str:
    """Create radial engineering degree ticks around centerpiece."""
    ticks = []
    r_inner = 96.0
    for deg in range(0, 360, 10):
        rad = math.radians(deg)
        major = deg % 30 == 0
        r_outer = 104.5 if major else 100.0
        stroke = "#E2B874" if major else "#8A8275"
        op = "0.55" if major else "0.30"
        sw = "1.2" if major else "0.75"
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
    """Render minimal hairline engineering stack pills on the left block."""
    tags = ["C / C++", "KOTLIN", "ARM64", "VULKAN", "ANDROID NDK"]
    x = 68.0
    y = 236
    h = 24
    parts = []
    for tag in tags:
        w = len(tag) * 6.8 + 28
        parts.append(
            f'<g transform="translate({x:.1f},{y})">'
            f'<rect width="{w:.1f}" height="{h}" rx="4" fill="#1B1916" stroke="#363028" stroke-width="1"/>'
            f'<rect x="10" y="10" width="4" height="4" fill="#E2B874" opacity="0.85"/>'
            f'<text x="20" y="15.5" fill="#E6DDD0" font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" '
            f'font-size="10" font-weight="600" letter-spacing="0.9">{tag}</text>'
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
        a_xw = 0.42 + phase
        a_yz = 0.28 + phase
        a_xz = 0.52
        a_zw = 0.18 + phase

        pts_4d = [project_4d_to_2d(rot_4d(v, a_xw, a_yz, a_xz, a_zw), scale=38.0) for v in t_verts]
        cube_paths.append(path_from_edges(pts_4d, cube_edges))
        strut_paths.append(path_from_edges(pts_4d, w_struts))
        for idx, (px, py) in enumerate(pts_4d):
            node_xs[idx].append(f"{px:.1f}")
            node_ys[idx].append(f"{py:.1f}")

        pts_3d = [project_3d_to_2d(rot_3d(v, 0.38 - phase, 0.25 - phase, 0.20), scale=79.0) for v in ico_verts]
        ico_paths.append(path_from_edges(pts_3d, ico_edges))

    animated = static_t is None
    rot_outer = ""
    rot_mid = ""
    rot_ticks = ""
    if animated:
        rot_outer = f'<animateTransform attributeName="transform" type="rotate" from="0 {CX} {CY}" to="360 {CX} {CY}" dur="48s" repeatCount="indefinite"/>'
        rot_mid = f'<animateTransform attributeName="transform" type="rotate" from="360 {CX} {CY}" to="0 {CX} {CY}" dur="32s" repeatCount="indefinite"/>'
        rot_ticks = f'<animateTransform attributeName="transform" type="rotate" from="0 {CX} {CY}" to="360 {CX} {CY}" dur="64s" repeatCount="indefinite"/>'
    else:
        deg_cw = static_t * 360.0
        deg_ccw = -static_t * 360.0
        rot_outer = f'<!-- static t={static_t:.2f} -->'
        _ = deg_cw, deg_ccw

    def anim_path(values: list[str]) -> str:
        if not animated:
            return ""
        joined = ";".join(values)
        return f'<animate attributeName="d" values="{joined}" dur="{DURATION_SEC}s" repeatCount="indefinite"/>'

    node_elements = []
    for idx in range(len(t_verts)):
        cx0 = node_xs[idx][0]
        cy0 = node_ys[idx][0]
        is_primary = (idx in (0, 5, 10, 15))
        r = "2.6" if is_primary else "1.9"
        fill = "#F3EBDD" if is_primary else "#E2B874"
        op = "0.95" if is_primary else "0.78"
        if animated:
            vx = ";".join(node_xs[idx])
            vy = ";".join(node_ys[idx])
            anim_xy = (
                f'<animate attributeName="cx" values="{vx}" dur="{DURATION_SEC}s" repeatCount="indefinite"/>'
                f'<animate attributeName="cy" values="{vy}" dur="{DURATION_SEC}s" repeatCount="indefinite"/>'
            )
        else:
            anim_xy = ""
        node_elements.append(
            f'<circle cx="{cx0}" cy="{cy0}" r="{r}" fill="{fill}" fill-opacity="{op}">{anim_xy}</circle>'
        )

    pulse_dot_anim = (
        '<animate attributeName="opacity" values="1;0.28;1" dur="2.6s" repeatCount="indefinite"/>'
        if animated
        else ""
    )
    ring_pulse_anim = (
        '<animate attributeName="r" values="4;10;4" dur="2.6s" repeatCount="indefinite"/>'
        '<animate attributeName="opacity" values="0.45;0;0.45" dur="2.6s" repeatCount="indefinite"/>'
        if animated
        else ""
    )

    static_rot_outer = f' transform="rotate({static_t * 90:.1f} {CX} {CY})"' if not animated else ""
    static_rot_mid = f' transform="rotate({-static_t * 135:.1f} {CX} {CY})"' if not animated else ""
    static_rot_ticks = f' transform="rotate({static_t * 60:.1f} {CX} {CY})"' if not animated else ""

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" aria-label="DFD // DFDX047 — Native ARM64 Ports, Static Recompilation, Hardware Telemetry">
  <defs>
    <clipPath id="heroClip">
      <rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" rx="12"/>
    </clipPath>
    <radialGradient id="bgAmbient" cx="78%" cy="50%" r="58%">
      <stop offset="0%" stop-color="#221D17"/>
      <stop offset="55%" stop-color="#151311"/>
      <stop offset="100%" stop-color="#121110"/>
    </radialGradient>
    <radialGradient id="coreGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#E2B874" stop-opacity="0.18"/>
      <stop offset="55%" stop-color="#C89B54" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#121110" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="goldRule" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#E2B874" stop-opacity="0.92"/>
      <stop offset="65%" stop-color="#C89B54" stop-opacity="0.42"/>
      <stop offset="100%" stop-color="#E2B874" stop-opacity="0.0"/>
    </linearGradient>
    <linearGradient id="vignetteLeft" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#121110" stop-opacity="0.65"/>
      <stop offset="45%" stop-color="#121110" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#121110" stop-opacity="0"/>
    </linearGradient>
  </defs>

  <g clip-path="url(#heroClip)">
    <!-- Base Surface -->
    <rect width="{WIDTH}" height="{HEIGHT}" fill="url(#bgAmbient)"/>

    <!-- Blueprint Drafting Grid -->
    {build_blueprint_grid()}
    <rect width="680" height="{HEIGHT}" fill="url(#vignetteLeft)"/>

    <!-- Core Ambient Glow Behind 4D Polyhedron -->
    <circle cx="{CX}" cy="{CY}" r="185" fill="url(#coreGlow)"/>

    <!-- Crosshair Engineering Axes -->
    <line x1="{CX - 156:.1f}" y1="{CY}" x2="{CX + 156:.1f}" y2="{CY}" stroke="#8A8275" stroke-opacity="0.22" stroke-width="0.75" stroke-dasharray="3 5"/>
    <line x1="{CX}" y1="{CY - 122:.1f}" x2="{CX}" y2="{CY + 122:.1f}" stroke="#8A8275" stroke-opacity="0.22" stroke-width="0.75" stroke-dasharray="3 5"/>
    <text x="{CX + 140:.1f}" y="{CY - 6:.1f}" fill="#8A8275" font-family="DejaVu Sans Mono, Menlo, Consolas, monospace" font-size="8.5" opacity="0.65">+X</text>
    <text x="{CX + 7:.1f}" y="{CY - 114:.1f}" fill="#8A8275" font-family="DejaVu Sans Mono, Menlo, Consolas, monospace" font-size="8.5" opacity="0.65">+Y</text>

    <!-- Concentric Astrolabe / Engineering Rings -->
    <g{static_rot_outer}>
      <circle cx="{CX}" cy="{CY}" r="122" fill="none" stroke="#8A8275" stroke-opacity="0.30" stroke-width="0.9" stroke-dasharray="6 6"/>
      <circle cx="{CX}" cy="{CY}" r="116" fill="none" stroke="#302A23" stroke-width="0.75"/>
      {rot_outer}
    </g>

    <g{static_rot_mid}>
      <circle cx="{CX}" cy="{CY}" r="109" fill="none" stroke="#E2B874" stroke-opacity="0.48" stroke-width="1.25" stroke-dasharray="50 22 14 22"/>
      {rot_mid}
    </g>

    <g{static_rot_ticks}>
      {build_degree_ticks()}
      {rot_ticks}
    </g>

    <!-- Outer Geodesic Icosahedron Wireframe -->
    <path d="{ico_paths[0]}" fill="none" stroke="#F3EBDD" stroke-opacity="0.20" stroke-width="0.85" stroke-linejoin="round">
      {anim_path(ico_paths)}
    </path>

    <!-- 4D Hypercube / Tesseract W-Struts -->
    <path d="{strut_paths[0]}" fill="none" stroke="#C89B54" stroke-opacity="0.70" stroke-width="1.15" stroke-linecap="round">
      {anim_path(strut_paths)}
    </path>

    <!-- 4D Hypercube / Tesseract Primary Cell Wireframe -->
    <path d="{cube_paths[0]}" fill="none" stroke="#E2B874" stroke-opacity="0.92" stroke-width="1.4" stroke-linecap="round">
      {anim_path(cube_paths)}
    </path>

    <!-- Tesseract Vertex Nodes -->
    {''.join(node_elements)}

    <!-- Corner Registration Brackets -->
    <path d="M18 32 L18 18 L32 18" fill="none" stroke="#E2B874" stroke-opacity="0.45" stroke-width="1.1"/>
    <path d="M1168 18 L1182 18 L1182 32" fill="none" stroke="#E2B874" stroke-opacity="0.45" stroke-width="1.1"/>
    <path d="M18 308 L18 322 L32 322" fill="none" stroke="#E2B874" stroke-opacity="0.45" stroke-width="1.1"/>
    <path d="M1168 322 L1182 322 L1182 308" fill="none" stroke="#E2B874" stroke-opacity="0.45" stroke-width="1.1"/>

    <!-- Top Telemetry Bar -->
    <text x="68" y="38" fill="#8A8275" font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" letter-spacing="1.8">SYS // ARCH-ARM64 · REV 2026</text>

    <g transform="translate(870, 34)">
      <circle cx="0" cy="0" r="6" fill="none" stroke="#E2B874" stroke-width="1" opacity="0.35">
        {ring_pulse_anim}
      </circle>
      <circle cx="0" cy="0" r="2.8" fill="#E2B874">
        {pulse_dot_anim}
      </circle>
      <text x="12" y="3.5" fill="#8A8275" font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" letter-spacing="1.6">VULKAN 1.3 · STATIC RECOMP · 60HZ</text>
    </g>

    <!-- Editorial Typography Block (Left Safe Zone: x=68..650) -->
    <line x1="68" y1="98" x2="96" y2="98" stroke="#E2B874" stroke-width="1.5"/>
    <text x="108" y="102" fill="#E2B874" font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" font-weight="600" letter-spacing="2.8">SYSTEMS &amp; ANDROID ENGINEERING</text>

    <text x="68" y="156" font-family="Georgia, 'DejaVu Serif', 'Times New Roman', serif" font-size="48" font-weight="700" letter-spacing="1.5">
      <tspan fill="#F3EBDD">DFD</tspan><tspan dx="10" fill="#E2B874">//</tspan><tspan dx="10" fill="#DDD3C4">DFDX047</tspan>
    </text>

    <rect x="68" y="174" width="528" height="1.5" fill="url(#goldRule)"/>

    <text x="68" y="205" fill="#B4A997" font-family="DejaVu Sans, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif" font-size="12" font-weight="600" letter-spacing="1.7">NATIVE ARM64 PORTS  ·  STATIC RECOMPILATION  ·  HARDWARE TELEMETRY</text>

    <!-- Stack Pills -->
    {build_tech_pills()}

    <!-- Bottom Telemetry Bar -->
    <text x="68" y="308" fill="#8A8275" font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" letter-spacing="1.5">38.7223 N · 9.1393 W // PORTUGAL</text>
    <text x="1132" y="308" text-anchor="end" fill="#8A8275" font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" letter-spacing="1.5">4D TESSERACT PROJECTION · R4 -&gt; R3 -&gt; R2</text>
  </g>

  <!-- Crisp Outer Hairline Border -->
  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="12" fill="none" stroke="#E2B874" stroke-opacity="0.24" stroke-width="1"/>
</svg>
'''
    return svg


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate animated geometric hero SVG.")
    parser.add_argument(
        "--output",
        default="assets/hero-geometry.svg",
        help="Output SVG path (default: assets/hero-geometry.svg)",
    )
    parser.add_argument(
        "--export-frames",
        default=None,
        help="Optional directory to export 4 static keyframe SVGs (t=0, 0.25, 0.5, 0.75) for visual QA.",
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
