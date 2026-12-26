#!/usr/bin/env python3
"""Generate Blueprint CAD Skill Dock SVGs (dark & light) with embedded skillicons logos."""

from __future__ import annotations

import re
import urllib.request
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent.parent / "assets"

SKILLS = [
    ("python", "Python"),
    ("pytorch", "PyTorch"),
    ("opencv", "OpenCV"),
    ("jupyter", "Jupyter"),
    ("cpp", "C++"),
    ("js", "JavaScript"),
    ("git", "Git"),
    ("linux", "Linux"),
]


def fetch_icon(slug: str, mode: str) -> str:
    if slug == "jupyter":
        url = "https://cdn.jsdelivr.net/gh/devicons/devicon/icons/jupyter/jupyter-original.svg"
        req = urllib.request.Request(url, headers={"User-Agent": "blueprint-cad-skill-dock"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            inner = resp.read().decode("utf-8")
        bg = "#242938" if mode == "dark" else "#F4F2ED"
        # Embed official Jupyter logo inside the same 256x256 rounded tile style as skillicons
        body = re.sub(r'^<svg[^>]*>|</svg>\s*$', '', inner.strip(), flags=re.S)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256" fill="none">'
            f'<rect width="256" height="256" fill="{bg}" rx="60"/>'
            f'<g transform="translate(38, 38) scale(1.40625)">{body}</g>'
            f'</svg>'
        )
    url = f"https://skillicons.dev/icons?i={slug}&theme={mode}"
    req = urllib.request.Request(url, headers={"User-Agent": "blueprint-cad-skill-dock"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw = resp.read().decode("utf-8")
    # Extract the inner <svg ...>...</svg> inside <g transform="translate(0, 0)">
    m = re.search(r'<g[^>]*>\s*(<svg\b.*?</svg>)\s*</g>', raw, re.S)
    if not m:
        raise RuntimeError(f"Could not parse icon SVG for {slug} ({mode})")
    return m.group(1)


def build_svg(mode: str) -> str:
    dark = mode == "dark"
    palette = {
        "bg": "#0A1E38" if dark else "#F4F9FF",
        "grid": "#1B4272" if dark else "#C2D9F2",
        "frame": "#5EA8F0" if dark else "#3C7FC4",
        "tile_bg": "#0D2442" if dark else "#FFFFFF",
        "tile_border": "#2A5A94" if dark else "#9EC0E6",
        "muted": "#72A2D4" if dark else "#567499",
        "text": "#ECF5FF" if dark else "#0C2340",
        "grid_op_min": "0.45" if dark else "0.55",
        "grid_op_maj": "0.75" if dark else "0.85",
    }
    accent = "#244683"
    uid = f"wdock-blueprint-cad-{mode}"

    W, H = 846, 138
    n = len(SKILLS)
    pad_x = 24
    gap = 12
    tile_w = (W - 2 * pad_x - gap * (n - 1)) / n  # ~89.25 px
    tile_h = 80
    tile_y = 44

    tiles = []
    for i, (slug, label) in enumerate(SKILLS):
        x = pad_x + i * (tile_w + gap)
        cx = x + tile_w / 2
        icon_size = 44
        ix = cx - icon_size / 2
        iy = tile_y + 10
        chamfer = 7

        # Namespace internal gradient/clip IDs so multiple icons don't collide in one SVG
        icon_svg = fetch_icon(slug, mode)
        icon_svg = re.sub(
            r'\bid="([^"]+)"',
            lambda m: f'id="{uid}-{slug}-{m.group(1)}"',
            icon_svg,
        )
        icon_svg = re.sub(
            r'url\(#([^)]+)\)',
            lambda m: f'url(#{uid}-{slug}-{m.group(1)})',
            icon_svg,
        )
        icon_svg = re.sub(
            r'xlink:href="#([^"]+)"',
            lambda m: f'xlink:href="#{uid}-{slug}-{m.group(1)}"',
            icon_svg,
        )
        icon_svg = re.sub(
            r'<svg([^>]*)width="256" height="256"',
            f'<svg\\1x="{ix:.1f}" y="{iy:.1f}" width="{icon_size}" height="{icon_size}"',
            icon_svg,
            count=1,
        )
        # Fallback if width/height not present on inner svg
        if f'width="{icon_size}"' not in icon_svg:
            icon_svg = re.sub(
                r'<svg\s+',
                f'<svg x="{ix:.1f}" y="{iy:.1f}" width="{icon_size}" height="{icon_size}" ',
                icon_svg,
                count=1,
            )

        pts = (
            f"{x + chamfer:.1f},{tile_y} "
            f"{x + tile_w:.1f},{tile_y} "
            f"{x + tile_w:.1f},{tile_y + tile_h - chamfer} "
            f"{x + tile_w - chamfer:.1f},{tile_y + tile_h} "
            f"{x:.1f},{tile_y + tile_h} "
            f"{x:.1f},{tile_y + chamfer}"
        )
        tiles.append(
            f'  <polygon points="{pts}" fill="{palette["tile_bg"]}" stroke="{palette["tile_border"]}" stroke-width="1.0"/>\n'
            f'  <rect x="{x + 12:.1f}" y="{tile_y}" width="16" height="2.2" fill="{accent}"/>\n'
            f'  {icon_svg}\n'
            f'  <text x="{cx:.1f}" y="{tile_y + 70}" text-anchor="middle" font-family=\'"JetBrains Mono", "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace\' font-size="9.0" font-weight="700" fill="{palette["text"]}">{label}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Skill Dock">
  <title>Skill Dock — Core Stack</title>
  <defs>
    <pattern id="gmin-{uid}" width="12" height="12" patternUnits="userSpaceOnUse">
      <path d="M 12 0 L 0 0 0 12" fill="none" stroke="{palette["grid"]}" stroke-opacity="{palette["grid_op_min"]}" stroke-width="0.6"/>
    </pattern>
    <pattern id="gmaj-{uid}" width="48" height="48" patternUnits="userSpaceOnUse">
      <rect width="48" height="48" fill="url(#gmin-{uid})"/>
      <path d="M 48 0 L 0 0 0 48" fill="none" stroke="{palette["grid"]}" stroke-opacity="{palette["grid_op_maj"]}" stroke-width="0.9"/>
    </pattern>
  </defs>

  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" fill="{palette["bg"]}"/>
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" fill="url(#gmaj-{uid})"/>
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" fill="none" stroke="{palette["frame"]}" stroke-width="1.2"/>
  <rect x="6.5" y="6.5" width="{W - 13}" height="{H - 13}" fill="none" stroke="{palette["frame"]}" stroke-opacity="0.45" stroke-width="0.8"/>

  <g stroke="{palette["frame"]}" stroke-opacity="0.65" stroke-width="0.8" fill="none"><circle cx="12" cy="12" r="3"/><line x1="6.5" y1="12" x2="17.5" y2="12"/><line x1="12" y1="6.5" x2="12" y2="17.5"/></g>
  <g stroke="{palette["frame"]}" stroke-opacity="0.65" stroke-width="0.8" fill="none"><circle cx="{W - 12}" cy="12" r="3"/><line x1="{W - 17.5}" y1="12" x2="{W - 6.5}" y2="12"/><line x1="{W - 12}" y1="6.5" x2="{W - 12}" y2="17.5"/></g>
  <g stroke="{palette["frame"]}" stroke-opacity="0.65" stroke-width="0.8" fill="none"><circle cx="12" cy="{H - 12}" r="3"/><line x1="6.5" y1="{H - 12}" x2="17.5" y2="{H - 12}"/><line x1="12" y1="{H - 17.5}" x2="12" y2="{H - 6.5}"/></g>
  <g stroke="{palette["frame"]}" stroke-opacity="0.65" stroke-width="0.8" fill="none"><circle cx="{W - 12}" cy="{H - 12}" r="3"/><line x1="{W - 17.5}" y1="{H - 12}" x2="{W - 6.5}" y2="{H - 12}"/><line x1="{W - 12}" y1="{H - 17.5}" x2="{W - 12}" y2="{H - 6.5}"/></g>

  <polygon points="27,12 110,12 110,25 105,30 22,30 22,17" fill="{accent}"/>
  <text x="66" y="24" text-anchor="middle" font-family='"JetBrains Mono", "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace' font-size="9.5" font-weight="700" letter-spacing="0.6" fill="#FFFFFF">SKILL DOCK</text>
  <text x="{W - 22}" y="24" text-anchor="end" font-family='"JetBrains Mono", "SFMono-Regular", Consolas, "Liberation Mono", Menlo, monospace' font-size="9.5" letter-spacing="0.5" fill="{palette["muted"]}">{n} MODULES</text>
  <line x1="16" y1="35.5" x2="{W - 16}" y2="35.5" stroke="{palette["grid"]}" stroke-dasharray="3 3" stroke-width="0.9"/>

{chr(10).join(tiles)}
</svg>
'''


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for mode in ("dark", "light"):
        out = OUT_DIR / f"skills-{mode}.svg"
        out.write_text(build_svg(mode), encoding="utf-8")
    print("Generated skills-dark.svg & skills-light.svg")


if __name__ == "__main__":
    main()
