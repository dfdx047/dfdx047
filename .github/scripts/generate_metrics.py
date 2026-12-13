#!/usr/bin/env python3
"""Fetch real GitHub metrics for dfdx047 and render Synthwave assets/projects-metrics.svg."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

WIDTH = 1200
HEIGHT = 486


def github_get(url: str, token: str | None) -> tuple[object, dict[str, str]]:
    """Perform a GitHub REST API GET request using standard library urllib."""
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "dfdx047-profile-metrics-generator",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = resp.read().decode("utf-8")
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            return json.loads(body), resp_headers
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub API HTTP {exc.code} for {url}: {detail}") from exc


def fetch_profile_metrics(username: str, token: str | None) -> dict:
    """Fetch user profile and paginate all public repositories."""
    user_data, _ = github_get(f"https://api.github.com/users/{username}", token)

    repos: list[dict] = []
    page = 1
    while True:
        url = f"https://api.github.com/users/{username}/repos?type=public&per_page=100&page={page}"
        batch, _ = github_get(url, token)
        if not isinstance(batch, list) or not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1

    sorted_repos = sorted(
        repos,
        key=lambda r: (
            -int(r.get("stargazers_count") or 0),
            -int(r.get("forks_count") or 0),
            str(r.get("name") or "").lower(),
        ),
    )

    total_stars = sum(int(r.get("stargazers_count") or 0) for r in repos)
    total_forks = sum(int(r.get("forks_count") or 0) for r in repos)
    public_repos = int(user_data.get("public_repos") or len(repos))
    followers = int(user_data.get("followers") or 0)

    return {
        "username": username,
        "total_stars": total_stars,
        "total_forks": total_forks,
        "public_repos": public_repos,
        "followers": followers,
        "top_repos": [
            {
                "name": str(r.get("name") or ""),
                "stars": int(r.get("stargazers_count") or 0),
                "forks": int(r.get("forks_count") or 0),
                "language": str(r.get("language") or "System"),
            }
            for r in sorted_repos[:6]
        ],
    }


def truncate_label(text: str, max_len: int = 26) -> str:
    """Safely truncate long repository names without breaking layout."""
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."


def lang_color(lang: str) -> tuple[str, str]:
    """Return (text_color, border_color) for a language pill."""
    mapping = {
        "C": ("#00F0FF", "#165C73"),
        "Kotlin": ("#FF2A85", "#6B1B4A"),
        "C++": ("#C77DFF", "#50287A"),
        "Python": ("#FFE156", "#66581A"),
    }
    return mapping.get(lang, ("#FFB703", "#6B4E16"))


def render_svg(data: dict) -> str:
    """Render vibrant Synthwave telemetry dashboard SVG from live metrics."""
    kpis = [
        ("TOTAL STARS", f"{data['total_stars']:,}", "#00F0FF"),
        ("TOTAL FORKS", f"{data['total_forks']:,}", "#FF2A85"),
        ("PUBLIC REPOS", f"{data['public_repos']:,}", "#C77DFF"),
        ("FOLLOWERS", f"{data['followers']:,}", "#FFB703"),
    ]

    kpi_cards = []
    card_w = 258
    card_gap = 16
    start_x = 60
    card_y = 66
    for idx, (label, value, accent) in enumerate(kpis):
        x = start_x + idx * (card_w + card_gap)
        kpi_cards.append(
            f'<g transform="translate({x},{card_y})">'
            f'<rect width="{card_w}" height="74" rx="8" fill="#150C2B" stroke="#321D5C" stroke-width="1"/>'
            f'<rect x="0" y="0" width="{card_w}" height="2.5" rx="1" fill="{accent}" opacity="0.92"/>'
            f'<text x="18" y="25" fill="#A594CC" font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" '
            f'font-size="10" font-weight="700" letter-spacing="1.6">{escape(label)}</text>'
            f'<text x="18" y="57" fill="#FFFFFF" font-family="DejaVu Sans, \'Segoe UI\', Roboto, Helvetica, Arial, sans-serif" '
            f'font-size="28" font-weight="800">{escape(value)}</text>'
            f'</g>'
        )

    top_repos = data["top_repos"]
    max_stars = max((r["stars"] for r in top_repos), default=1)
    if max_stars <= 0:
        max_stars = 1

    rows = []
    row_start_y = 188
    row_h = 41
    bar_x = 468
    bar_max_w = 432

    star_path = "M6 0.8L7.55 4.05L11.1 4.55L8.52 7.04L9.14 10.58L6 8.9L2.86 10.58L3.48 7.04L0.9 4.55L4.45 4.05Z"
    fork_path = "M3.5 1.5a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3Zm5 0a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3ZM6 7.5a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3ZM3.5 4.5v1.1c0 .7.5 1.2 1.2 1.2h2.6c.7 0 1.2-.5 1.2-1.2V4.5M6 6.8v1"

    for idx, repo in enumerate(top_repos):
        y = row_start_y + idx * row_h
        rank = f"{idx + 1:02d}"
        name = truncate_label(repo["name"], 25)
        lang = repo["language"]
        stars = repo["stars"]
        forks = repo["forks"]

        ratio = stars / max_stars
        bar_w = max(48.0, round(bar_max_w * ratio, 1)) if stars > 0 else 0.0
        lang_w = max(56, len(lang) * 7 + 18)
        l_text, l_border = lang_color(lang)
        anim_dur = 0.65 + idx * 0.11

        star_label = "STAR" if stars == 1 else "STARS"
        fork_label = "FORK" if forks == 1 else "FORKS"

        row_bg = "#140B29" if idx % 2 == 0 else "#100822"
        rows.append(
            f'<g transform="translate(60,{y})">'
            f'<rect width="1080" height="35" rx="6" fill="{row_bg}" stroke="#2A184D" stroke-width="0.9"/>'
            f'<text x="16" y="21.5" fill="#00F0FF" font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" '
            f'font-size="11.5" font-weight="700">{rank}</text>'
            f'<text x="48" y="22" fill="#F8F4FF" font-family="DejaVu Sans, \'Segoe UI\', Roboto, Helvetica, Arial, sans-serif" '
            f'font-size="13.5" font-weight="700">{escape(name)}</text>'
            f'<rect x="304" y="8.5" width="{lang_w}" height="18" rx="4" fill="#1D1038" stroke="{l_border}" stroke-width="0.9"/>'
            f'<text x="{304 + lang_w / 2:.1f}" y="21" text-anchor="middle" fill="{l_text}" '
            f'font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" font-weight="700">{escape(lang)}</text>'
            f'<rect x="{bar_x - 60}" y="13.5" width="{bar_max_w}" height="8" rx="4" fill="#1F133A"/>'
            f'<rect x="{bar_x - 60}" y="13.5" width="{bar_w}" height="8" rx="4" fill="url(#barSynth)">'
            f'<animate attributeName="width" values="0;{bar_w}" keyTimes="0;1" calcMode="spline" keySplines="0.22 1 0.36 1" dur="{anim_dur:.2f}s" begin="0s" fill="freeze"/>'
            f'</rect>'
            f'<g transform="translate(886,11.5)">'
            f'<path d="{star_path}" fill="#00F0FF"/>'
            f'</g>'
            f'<text x="903" y="21.5" fill="#FFFFFF" font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" '
            f'font-size="11.5" font-weight="700">{stars:,}</text>'
            f'<text x="938" y="21.5" fill="#9D8EC4" font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" '
            f'font-size="9.5">{star_label}</text>'
            f'<g transform="translate(992,11.5)">'
            f'<path d="{fork_path}" fill="none" stroke="#FF2A85" stroke-width="1.3" stroke-linecap="round"/>'
            f'</g>'
            f'<text x="1008" y="21.5" fill="#E3D9FF" font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" '
            f'font-size="11.5" font-weight="600">{forks:,}</text>'
            f'<text x="1034" y="21.5" fill="#9D8EC4" font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" '
            f'font-size="9.5">{fork_label}</text>'
            f'</g>'
        )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" aria-label="Synthwave Live GitHub Repository Telemetry for dfdx047">
  <defs>
    <clipPath id="panelClip">
      <rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" rx="12"/>
    </clipPath>
    <linearGradient id="panelBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0A0618"/>
      <stop offset="55%" stop-color="#110824"/>
      <stop offset="100%" stop-color="#17092E"/>
    </linearGradient>
    <linearGradient id="barSynth" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#9D4EDD"/>
      <stop offset="52%" stop-color="#FF2A85"/>
      <stop offset="100%" stop-color="#00F0FF"/>
    </linearGradient>
    <linearGradient id="synthBorder" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#00F0FF" stop-opacity="0.52"/>
      <stop offset="50%" stop-color="#9D4EDD" stop-opacity="0.42"/>
      <stop offset="100%" stop-color="#FF2A85" stop-opacity="0.52"/>
    </linearGradient>
    <radialGradient id="topGlow" cx="18%" cy="0%" r="55%">
      <stop offset="0%" stop-color="#00F0FF" stop-opacity="0.09"/>
      <stop offset="100%" stop-color="#0A0618" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="bottomGlow" cx="85%" cy="100%" r="55%">
      <stop offset="0%" stop-color="#FF2A85" stop-opacity="0.11"/>
      <stop offset="100%" stop-color="#0A0618" stop-opacity="0"/>
    </radialGradient>
  </defs>

  <g clip-path="url(#panelClip)">
    <rect width="{WIDTH}" height="{HEIGHT}" fill="url(#panelBg)"/>
    <rect width="{WIDTH}" height="{HEIGHT}" fill="url(#topGlow)"/>
    <rect width="{WIDTH}" height="{HEIGHT}" fill="url(#bottomGlow)"/>

    <!-- Subtle Retrowave Bottom Horizon Accent -->
    <line x1="0" y1="452" x2="{WIDTH}" y2="452" stroke="#FF2A85" stroke-opacity="0.12" stroke-width="0.8"/>
    <line x1="0" y1="468" x2="{WIDTH}" y2="468" stroke="#9D4EDD" stroke-opacity="0.10" stroke-width="0.8"/>

    <!-- Header Telemetry Strip -->
    <g transform="translate(60, 38)">
      <circle cx="5" cy="-3.5" r="6" fill="none" stroke="#00F0FF" stroke-width="1.1" opacity="0.45">
        <animate attributeName="r" values="4;9;4" dur="2.6s" repeatCount="indefinite"/>
        <animate attributeName="opacity" values="0.55;0;0.55" dur="2.6s" repeatCount="indefinite"/>
      </circle>
      <circle cx="5" cy="-3.5" r="2.8" fill="#00F0FF">
        <animate attributeName="opacity" values="1;0.35;1" dur="2.6s" repeatCount="indefinite"/>
      </circle>
      <text x="19" y="0" fill="#F8F4FF" font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" font-weight="700" letter-spacing="1.8">LIVE REPOSITORY TELEMETRY // DFDX047</text>
      <text x="1080" y="0" text-anchor="end" fill="#B8A9D9" font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" letter-spacing="1.4">STACK: C · C++ · KOTLIN · VULKAN · ARM64</text>
    </g>

    <line x1="60" y1="50" x2="1140" y2="50" stroke="#2F1B54" stroke-width="1"/>

    <!-- KPI Cards -->
    {''.join(kpi_cards)}

    <!-- Section Subheader -->
    <text x="60" y="170" fill="#FF2A85" font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" font-weight="700" letter-spacing="1.8">TOP 6 PUBLIC REPOSITORIES BY STARS</text>
    <line x1="340" y1="166.5" x2="1140" y2="166.5" stroke="#2F1B54" stroke-width="1"/>

    <!-- Ranked Project Rows -->
    {''.join(rows)}

    <!-- Footer -->
    <line x1="60" y1="448" x2="1140" y2="448" stroke="#2F1B54" stroke-width="1"/>
    <text x="60" y="468" fill="#9D8EC4" font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" letter-spacing="1.4">SOURCE: GITHUB REST API · RANKED BY STARS · AUTO-SYNCED</text>
    <text x="1140" y="468" text-anchor="end" fill="#00F0FF" font-family="DejaVu Sans Mono, SFMono-Regular, Menlo, Consolas, monospace" font-size="9.5" letter-spacing="1.4">GITHUB.COM/DFDX047</text>
  </g>

  <rect x="0.6" y="0.6" width="{WIDTH - 1.2}" height="{HEIGHT - 1.2}" rx="12" fill="none" stroke="url(#synthBorder)" stroke-width="1.2"/>
</svg>
'''
    return svg


def main() -> int:
    username = os.environ.get("GITHUB_USERNAME", "dfdx047").strip() or "dfdx047"
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or None
    out_path = Path(os.environ.get("METRICS_OUTPUT", "assets/projects-metrics.svg"))

    data = fetch_profile_metrics(username, token)
    svg = render_svg(data)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(svg, encoding="utf-8")

    print(
        f"Generated {out_path} | repos={data['public_repos']} stars={data['total_stars']} "
        f"forks={data['total_forks']} followers={data['followers']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
